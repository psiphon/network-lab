from app.services.pihole_client import PiholeClient
import app.services.pihole_client as ph_mod


class FakeResp:
    def __init__(self, status_code=200, json_data=None, text=''):
        self.status_code = status_code
        self._json = json_data or {"status": "ok"}
        self.text = text

    def json(self):
        return self._json


def test_add_a_record_writes_log(monkeypatch, tmp_path):
    monkeypatch.setattr(ph_mod, 'LOG_PATH', str(tmp_path / 'pihole.log'))
    client = PiholeClient(base_url='http://127.0.0.1')

    class C:
        def post(self, url, data=None):
            return FakeResp(200, {"result": "ok"})

    client.client = C()
    res = client.add_a_record('printer.local', '10.0.0.50')
    assert res.get('result') == 'ok'
    assert (tmp_path / 'pihole.log').exists()


def test_delete_record_writes_log(monkeypatch, tmp_path):
    monkeypatch.setattr(ph_mod, 'LOG_PATH', str(tmp_path / 'pihole.log'))
    client = PiholeClient()

    class C:
        def post(self, url, data=None):
            return FakeResp(200, {"result": "deleted"})

    client.client = C()
    res = client.delete_record('printer.local')
    assert res.get('result') == 'deleted'
    assert (tmp_path / 'pihole.log').exists()
