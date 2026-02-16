import sys
import types

# Inject a lightweight fake httpx module so tests don't require external deps
httpx = types.ModuleType("httpx")

class DummyResponse:
    def __init__(self, status_code=200, json_data=None, text=''):
        self.status_code = status_code
        self._json_data = json_data or {}
        self.text = text

    def json(self):
        return self._json_data

class DummyClient:
    def __init__(self, *args, **kwargs):
        pass

    def post(self, *args, **kwargs):
        return DummyResponse(200, {"ok": True})

    def get(self, *args, **kwargs):
        return DummyResponse(200, {"ok": True})

httpx.Client = DummyClient
sys.modules['httpx'] = httpx

from backend.app.services.pihole_client import PiholeClient
from backend.app.plugins.registry import PluginRegistry

class DummyKea:
    def reserve_static_lease(self, mac, ip, hostname):
        return {"result": "ok", "mac": mac, "ip": ip, "hostname": hostname}


def test_pihole_client_default_base_url():
    pc = PiholeClient()
    assert pc.base_url == "http://pihole"


def test_plugin_kea_reserve_calls_keaclient():
    reg = PluginRegistry(DummyKea())
    res = reg.call("kea", "reserve", {"mac": "aa:bb:cc:dd:ee:ff", "ip": "192.168.3.10", "hostname": "test-host"})
    assert res["result"] == "ok"
    assert res["mac"] == "aa:bb:cc:dd:ee:ff"


def test_plugin_pihole_add_and_delete_record():
    reg = PluginRegistry(DummyKea())
    # add record
    res = reg.call("pihole", "add_record", {"hostname": "myhost", "ip": "1.2.3.4"})
    assert isinstance(res, dict)
    assert res.get("ok") is True
    # delete record
    res2 = reg.call("pihole", "delete_record", {"hostname": "myhost"})
    assert isinstance(res2, dict)
