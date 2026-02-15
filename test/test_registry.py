from app.plugins.registry import PluginRegistry, get_registry


def test_registry_loads_plugins():
    registry = get_registry()
    names = registry.list_plugins()
    assert isinstance(names, list)
    # kea plugin should be present in repo
    assert 'kea' in names


def test_registry_call_reserve(monkeypatch):
    registry = get_registry()

    # monkeypatch the underlying kea client method to avoid external calls
    def fake_reserve(mac, ip, hostname):
        return {"status": "ok", "mac": mac, "ip": ip}

    monkeypatch.setattr(registry.kea, 'reserve_static_lease', fake_reserve)
    res = registry.call('kea', 'reserve', {'mac': 'AA:BB:CC', 'ip': '10.0.0.50', 'hostname': 'printer'})
    assert res['status'] == 'ok'
