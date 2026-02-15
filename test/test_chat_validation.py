import json
import httpx
from fastapi.testclient import TestClient
from app.main import app


class FakeLLMResp:
    def __init__(self, text):
        self._text = text

    def json(self):
        return {"generated_text": self._text}


async def fake_llm_post_invalid(self, url, json=None, timeout=None):
    # Return a JSON intent with missing required fields (invalid params)
    generated = '{"plugin":"kea","action":"reserve","params":{"mac":"AA:BB:CC"}}'
    return FakeLLMResp(generated)


def test_chat_validation_prevents_call(monkeypatch, tmp_path):
    monkeypatch.setattr(httpx.AsyncClient, 'post', fake_llm_post_invalid)

    # Replace get_registry to assert it is NOT called due to validation
    called = {'invoked': False}

    def fake_get_registry():
        class FakeRegistry:
            def call(self, *args, **kwargs):
                called['invoked'] = True
                return {}
        return FakeRegistry()

    monkeypatch.setattr('app.chat.get_registry', fake_get_registry)

    client = TestClient(app)
    resp = client.post('/api/chat/', json={'text': 'Reserve printer', 'actor': 'tester'})
    body = resp.content.decode('utf-8')
    # Since params missing ip/hostname, validation should fail and tool result should indicate validation_failed
    assert '==TOOL_RESULT==' in body
    assert 'validation_failed' in body
    assert called['invoked'] is False
