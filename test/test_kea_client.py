from app.services.kea_client import KeaClient
import app.services.kea_client as kc_mod


class FakeResp:
    def __init__(self, status_code=200, json_data=None, text=''):
        self.status_code = status_code
        self._json = json_data or {}
        self.text = text

    def json(self):
        return self._json


def test_list_leases(monkeypatch):
    kc = KeaClient()

    class C:
        def post(self, url, json=None):
            return FakeResp(200, {"leases": [{"ip-address": "10.0.0.5"}]})

    kc.client = C()
    res = kc.list_leases()
    assert isinstance(res, dict)
    assert 'leases' in res


def test_reserve_static_lease_writes_log(monkeypatch, tmp_path):
    monkeypatch.setattr(kc_mod, 'LOG_PATH', str(tmp_path / 'kea.log'))
    kc = KeaClient()

    class C:
        def post(self, url, json=None):
            return FakeResp(200, {"result": "ok"})

    kc.client = C()
    res = kc.reserve_static_lease('AA:BB:CC:DD:EE:FF', '10.0.0.50', 'printer')
    assert res == {"result": "ok"}
    # ensure log file was created
    assert (tmp_path / 'kea.log').exists()
