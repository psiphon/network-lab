import json
import os
from typing import Dict, Any
from app.services.kea_client import KeaClient
from app.services.pihole_client import PiholeClient

PLUGINS_DIR = os.path.join(os.path.dirname(__file__), '..', 'mcp', 'plugins')


class PluginRegistry:
    def __init__(self, kea: KeaClient):
        self.kea = kea
        self.pihole = PiholeClient()
        self.plugins = self.load_plugins()

    def load_plugins(self) -> Dict[str, Any]:
        plugins = {}
        path = os.path.abspath(PLUGINS_DIR)
        if not os.path.isdir(path):
            return plugins
        for fname in os.listdir(path):
            if not fname.endswith('.json'):
                continue
            with open(os.path.join(path, fname), 'r', encoding='utf-8') as f:
                try:
                    meta = json.load(f)
                    plugins[meta.get('name')] = meta
                except Exception:
                    continue
        return plugins

    def list_plugins(self):
        return list(self.plugins.keys())

    def call(self, plugin_name: str, action: str, params: Dict[str, Any]):
        # For now, only 'kea' local plugin is supported
        if plugin_name == 'kea':
            if action == 'reserve':
                mac = params.get('mac')
                ip = params.get('ip')
                hostname = params.get('hostname')
                return self.kea.reserve_static_lease(mac, ip, hostname)
        if plugin_name == 'pihole':
            if action == 'add_record':
                hostname = params.get('hostname')
                ip = params.get('ip')
                return self.pihole.add_a_record(hostname, ip)
            if action == 'delete_record':
                hostname = params.get('hostname')
                return self.pihole.delete_record(hostname)
        raise RuntimeError(f"Unsupported plugin/action: {plugin_name}/{action}")


def get_registry():
    kea_url = os.getenv("KEA_REST_URL", "http://kea:8080")
    kea = KeaClient(base_url=kea_url)
    return PluginRegistry(kea)
