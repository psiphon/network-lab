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

LLM_ENDPOINT = os.getenv('LLM_ENDPOINT', 'http://ai_model:80')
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
        # Call OpenAI-compatible LLM endpoints (try common paths) and extract text
        def _extract_text(resp_json):
            try:
                if isinstance(resp_json, dict):
                    if 'generated_text' in resp_json:
                        return resp_json['generated_text']
                    if 'choices' in resp_json and isinstance(resp_json['choices'], list) and len(resp_json['choices'])>0:
                        c = resp_json['choices'][0]
                        if isinstance(c, dict):
                            if 'text' in c:
                                return c['text']
                            if 'message' in c:
                                m = c['message']
                                if isinstance(m, dict):
                                    if 'content' in m:
                                        if isinstance(m['content'], str):
                                            return m['content']
                                        if isinstance(m['content'], list):
                                            parts = []
                                            for it in m['content']:
                                                if isinstance(it, dict) and 'text' in it:
                                                    parts.append(it['text'])
                                                elif isinstance(it, str):
                                                    parts.append(it)
                                            return ''.join(parts)
                    if 'output' in resp_json:
                        out = resp_json['output']
                        if isinstance(out, list) and len(out)>0:
                            first = out[0]
                            if isinstance(first, dict) and 'content' in first:
                                content = first['content']
                                if isinstance(content, list):
                                    parts = []
                                    for it in content:
                                        if isinstance(it, dict) and 'text' in it:
                                            parts.append(it['text'])
                                        elif isinstance(it, str):
                                            parts.append(it)
                                    return ''.join(parts)
                                if isinstance(content, str):
                                    return content
            except Exception:
                pass
            try:
                return json.dumps(resp_json)
            except Exception:
                return ''

        async def fetch_llm(prompt, max_new_tokens=256, temperature=0.2):
            async with httpx.AsyncClient() as client:
                endpoints = [
                    ('/responses', {'model': os.getenv('MODEL_NAME','smollm'), 'input': prompt, 'max_new_tokens': max_new_tokens, 'temperature': temperature}),
                    ('/v1/responses', {'model': os.getenv('MODEL_NAME','smollm'), 'input': prompt, 'max_new_tokens': max_new_tokens, 'temperature': temperature}),
                    ('/chat/completions', {'model': os.getenv('MODEL_NAME','smollm'), 'messages':[{'role':'user','content':prompt}], 'max_tokens': max_new_tokens, 'temperature': temperature}),
                    ('/v1/chat/completions', {'model': os.getenv('MODEL_NAME','smollm'), 'messages':[{'role':'user','content':prompt}], 'max_tokens': max_new_tokens, 'temperature': temperature}),
                    ('/completions', {'prompt': prompt, 'max_tokens': max_new_tokens, 'temperature': temperature}),
                    ('/generate', {'inputs': prompt, 'parameters': {'max_new_tokens': max_new_tokens, 'temperature': temperature}}),
                ]
                for suffix, payload in endpoints:
                    url = LLM_ENDPOINT.rstrip('/') + suffix
                    try:
                        r = await client.post(url, json=payload, timeout=30.0)
                        if r.status_code >= 400:
                            continue
                        resp_json = r.json()
                        text = _extract_text(resp_json)
                        if text:
                            return text
                    except Exception:
                        continue
                raise HTTPException(status_code=502, detail='LLM endpoint failed')

        try:
            parsed = await fetch_llm(prompt, max_new_tokens=256, temperature=0.2)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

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
