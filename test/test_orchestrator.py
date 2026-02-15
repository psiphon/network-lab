import json
import httpx
from fastapi.testclient import TestClient
from app.main import app


class FakeResp:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


async def fake_post(self, url, json=None, timeout=None):
    # Return a simulated LLM response containing JSON intent
    generated = '{"plugin":"kea","action":"reserve","params":{"mac":"AA:BB:CC:DD:EE:FF","ip":"10.0.0.50","hostname":"printer"}}'
    return FakeResp({"generated_text": generated})


def test_orchestrator_parses_and_calls(monkeypatch, tmp_path):
    # Patch httpx.AsyncClient.post used by orchestrator
    monkeypatch.setattr(httpx.AsyncClient, 'post', fake_post)

    # Ensure orchestrator logs to tmp path
    import app.orchestrator as orch
    monkeypatch.setattr(orch, 'LOG_PATH', str(tmp_path / 'orch.log'))

    client = TestClient(app)
    resp = client.post('/api/orchestrate/', json={"text": "Reserve printer 10.0.0.50", "actor": "tester"})
    assert resp.status_code == 200
    body = resp.json()
    assert 'request_id' in body
    assert 'result' in body
