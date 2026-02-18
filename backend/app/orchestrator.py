from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import os
import httpx
import json
import time
import uuid
from app.plugins.registry import get_registry
from app.mcp.template import render_template

router = APIRouter()

LLM_ENDPOINT = os.getenv('LLM_ENDPOINT', 'http://127.0.0.1:8001')
LOG_PATH = '/var/log/home_lab/orchestrator-audit.log'


class OrchestrateRequest(BaseModel):
    text: str
    source: str = 'ui'
    actor: str = 'user'


@router.post('/')
async def orchestrate(req: OrchestrateRequest):
    request_id = str(uuid.uuid4())
    ts = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    # Build a prompt using template if available
    rendered = render_template('orchestrator_prompt', user_text=req.text)
    if rendered:
        prompt = rendered
    else:
        prompt = (
            'Parse the user intent and output JSON with fields: action (dhcp.reserve), plugin (kea), '
            'and params (mac, ip, hostname). Respond with JSON only.'
            '\nUser: ' + req.text
        )

    try:
        # Call LLM endpoint (assumes text-generation-inference style)
        async with httpx.AsyncClient() as client:
            payload = {"inputs": prompt, "parameters": {"max_new_tokens": 256, "temperature": 0.2}}
            r = await client.post(LLM_ENDPOINT + '/generate', json=payload, timeout=30.0)
            llm_out = r.json()
            # Extract text from several possible response formats
            if isinstance(llm_out, dict) and 'generated_text' in llm_out:
                parsed = llm_out['generated_text']
            elif isinstance(llm_out, list) and len(llm_out) > 0 and 'generated_text' in llm_out[0]:
                parsed = llm_out[0]['generated_text']
            else:
                parsed = json.dumps(llm_out)

            # Detect if the model echoed the prompt; try to extract trailing JSON or fail quickly
            try:
                parsed_trim = parsed.strip()
                prompt_trim = prompt.strip()
                if parsed_trim == prompt_trim or parsed_trim.startswith(prompt_trim):
                    tail = parsed[len(prompt):].strip() if len(parsed) > len(prompt) else ''
                    if tail:
                        parsed = tail
                    else:
                        raise HTTPException(status_code=502, detail='LLM echoed prompt; no generated output')
            except HTTPException:
                raise
            except Exception:
                # proceed to parsing attempt
                pass

        # Try to parse returned JSON
        try:
            intent = json.loads(parsed)
        except Exception:
            raise HTTPException(status_code=400, detail='LLM did not return valid JSON')

        # audit log
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps({
                'timestamp': ts,
                'request_id': request_id,
                'actor': req.actor,
                'source': req.source,
                'text': req.text,
                'intent': intent
            }) + '\n')

        # Execute plugin call via registry
        registry = get_registry()
        plugin = intent.get('plugin')
        action = intent.get('action')
        params = intent.get('params', {})
        if not plugin or not action:
            raise HTTPException(status_code=400, detail='Invalid intent: missing plugin/action')

        result = registry.call(plugin, action, params)

        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps({
                'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                'request_id': request_id,
                'outcome': 'success',
                'result': result
            }) + '\n')

        return {'request_id': request_id, 'result': result}

    except HTTPException:
        raise
    except Exception as e:
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'error': str(e)}) + '\n')
        raise HTTPException(status_code=500, detail=str(e))
