import json
import httpx
from fastapi.testclient import TestClient
from app.main import app
from app.plugins.registry import get_registry


class FakeLLMResp:
    def __init__(self, text):
        self._text = text

    def json(self):
        return {"generated_text": self._text}


async def fake_llm_post(self, url, json=None, timeout=None):
    # Return a JSON intent instructing kea reserve
    generated = '{"plugin":"kea","action":"reserve","params":{"mac":"AA:BB:CC:DD:EE:FF","ip":"10.0.0.50","hostname":"printer"}}'
    return FakeLLMResp(generated)


def test_chat_stream_calls_plugin(monkeypatch, tmp_path):
    # Patch LLM call
    monkeypatch.setattr(httpx.AsyncClient, 'post', fake_llm_post)

    # Patch registry.call to observe invocation
    called = {}

    def fake_call(plugin_name, action, params):
        called['plugin'] = plugin_name
        called['action'] = action
        called['params'] = params
        return {'status': 'ok'}

    # Replace get_registry to return object with call() and plugins metadata
    class FakeRegistry:
        def __init__(self):
            # minimal plugin manifest matching kea.plugin.json
            self.plugins = {
                'kea': {
                    'name': 'kea',
                    'actions': [
                        {'name': 'reserve', 'schema': {'type': 'object', 'properties': {'mac': {'type':'string'}, 'ip': {'type':'string'}, 'hostname': {'type':'string'}}, 'required':['mac','ip','hostname']}}
                    ]
                }
            }

        def call(self, plugin_name, action, params):
            return fake_call(plugin_name, action, params)

    monkeypatch.setattr('app.chat.get_registry', lambda: FakeRegistry())

    client = TestClient(app)
    # Use streaming response
    resp = client.post('/api/chat/', json={'text': 'Reserve printer 10.0.0.50', 'actor': 'tester'})
    body = resp.content.decode('utf-8')
    # The output should include the tool result JSON after separator
    assert '==TOOL_RESULT==' in body
    assert called.get('plugin') == 'kea'
    assert called.get('action') == 'reserve'
    assert called.get('params', {}).get('ip') == '10.0.0.50'
