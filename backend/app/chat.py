from fastapi import APIRouter, Request, HTTPException
from starlette.responses import StreamingResponse
import os
import httpx
import json
import time
import uuid
from app.plugins.registry import get_registry
from jsonschema import validate, ValidationError
from app.mcp.template import render_template

router = APIRouter()

LLM_ENDPOINT = os.getenv('LLM_ENDPOINT', 'http://127.0.0.1:8001')
LOG_PATH = '/var/log/home_lab/chat-audit.log'
TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), 'mcp', 'prompt_templates.json')


def _stream_text(text: str, delay: float = 0.01):
    """Yield the text in small chunks to simulate streaming from an LLM."""
    for i in range(0, len(text), 32):
        yield text[i:i+32]
        time.sleep(delay)


def load_template(key: str) -> str:
    try:
        with open(TEMPLATE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get(key)
    except Exception:
        return None


@router.post('/')
async def chat(payload: dict):
    text = payload.get('text')
    actor = payload.get('actor', 'user')
    if not text:
        raise HTTPException(status_code=400, detail='missing text')

    # Basic input sanitization
    if not isinstance(text, str) or len(text) > 4000:
        raise HTTPException(status_code=400, detail='text too long')
    # reject non-printable/control characters except common whitespace
    if any(ord(c) < 9 for c in text):
        raise HTTPException(status_code=400, detail='invalid characters in text')

    request_id = str(uuid.uuid4())
    ts = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    # Audit user input
    with open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'timestamp': ts, 'request_id': request_id, 'actor': actor, 'text': text}) + '\n')

    # Render prompt template if present
    rendered = render_template('chat_instruction', user_text=text)
    if rendered:
        prompt = rendered
    else:
        prompt = (
            'You are a home lab assistant. Either reply with a short answer, or if the user requests a network action, '
            'output a JSON object only with keys: plugin, action, params. Examples: {"plugin":"kea","action":"reserve","params":{...}}. '
            'User: ' + text
        )

    # Call LLM (non-streaming) and then stream results to client while detecting a tool-call JSON
    async with httpx.AsyncClient() as client:
        payload = {"inputs": prompt, "parameters": {"max_new_tokens": 256, "temperature": 0.2}}
        try:
            r = await client.post(LLM_ENDPOINT + '/generate', json=payload, timeout=30.0)
        except httpx.TimeoutException as e:
            # LLM didn't respond in a timely manner
            raise HTTPException(status_code=504, detail='LLM endpoint timeout')
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        llm_out = r.json()
        if isinstance(llm_out, dict) and 'generated_text' in llm_out:
            generated = llm_out['generated_text']
        elif isinstance(llm_out, list) and len(llm_out) > 0 and 'generated_text' in llm_out[0]:
            generated = llm_out[0]['generated_text']
        else:
            generated = json.dumps(llm_out)

        # Detect and correct common 'echo the prompt' behavior from some servers
        try:
            gen_trim = generated.strip()
            prompt_trim = prompt.strip()
            if gen_trim == prompt_trim or gen_trim.startswith(prompt_trim):
                tail = generated[len(prompt):].strip() if len(generated) > len(prompt) else ''
                if tail:
                    generated = tail
                else:
                    generated = "Sorry, the model returned no generated text. Please try again."
        except Exception:
            pass

    async def event_stream():
        # Stream model text in chunks
        for chunk in _stream_text(generated):
            yield chunk

        # After streaming text, if model returned a JSON intent, attempt to parse and call plugin
        try:
            intent = json.loads(generated)
        except Exception:
            intent = None

        if intent and 'plugin' in intent and 'action' in intent:
            registry = get_registry()
            plugin = intent.get('plugin')
            action = intent.get('action')
            params = intent.get('params', {})

            # Validate params against plugin manifest schema if available
            plugin_meta = registry.plugins.get(plugin)
            valid = True
            validation_error = None
            if plugin_meta:
                # find action schema
                action_schema = None
                for a in plugin_meta.get('actions', []):
                    if a.get('name') == action:
                        action_schema = a.get('schema')
                        break
                if action_schema:
                    try:
                        validate(instance=params, schema=action_schema)
                    except ValidationError as ve:
                        valid = False
                        validation_error = str(ve)

            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps({'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'request_id': request_id, 'intent': intent, 'valid': valid}) + '\n')

            if not valid:
                # stream validation error as tool result
                yield '\n==TOOL_RESULT==\n'
                yield json.dumps({'error': 'validation_failed', 'detail': validation_error})
            else:
                try:
                    result = registry.call(plugin, action, params)
                except Exception as e:
                    result = {'error': str(e)}

                # Stream a separator and the tool result as JSON
                yield '\n==TOOL_RESULT==\n'
                yield json.dumps({'plugin': plugin, 'action': action, 'result': result})
                with open(LOG_PATH, 'a', encoding='utf-8') as f:
                    f.write(json.dumps({'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'request_id': request_id, 'tool_result': result}) + '\n')

    return StreamingResponse(event_stream(), media_type='text/plain')
