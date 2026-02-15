from fastapi.testclient import TestClient
from app.main import app


def test_status_endpoint():
    client = TestClient(app)
    r = client.get('/api/status')
    assert r.status_code == 200
    assert r.json().get('status') == 'ok'


def test_devices_endpoint(monkeypatch):
    from app import main

    def fake_leases():
        return {"leases": [{"ip-address": "10.0.0.10"}]}

    monkeypatch.setattr(main.kea, 'list_leases', fake_leases)
    client = TestClient(app)
    r = client.get('/api/devices')
    assert r.status_code == 200
    body = r.json()
    # Expect a list of leases
    assert isinstance(body, list)
    assert len(body) > 0
