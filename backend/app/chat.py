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

LLM_ENDPOINT = os.getenv('LLM_ENDPOINT', 'http://model-runner.docker.internal/engines')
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

    # Call LLM using OpenAI-compatible endpoints (try several common paths)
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
        generated = await fetch_llm(prompt, max_new_tokens=256, temperature=0.2)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Post-process model output, call plugins if model returned JSON intent, and return structured messages
    try:
        intent = json.loads(generated)
    except Exception:
        intent = None

    tool_msg = None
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
            tool_msg = {'role': 'tool', 'content': json.dumps({'error': 'validation_failed', 'detail': validation_error})}
        else:
            try:
                result = registry.call(plugin, action, params)
            except Exception as e:
                result = {'error': str(e)}
            tool_msg = {'role': 'tool', 'content': json.dumps({'plugin': plugin, 'action': action, 'result': result})}
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps({'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'request_id': request_id, 'tool_result': result}) + '\n')

    messages = [
        {'role': 'user', 'content': text},
        {'role': 'assistant', 'content': generated}
    ]
    if tool_msg:
        messages.append(tool_msg)

    return messages
