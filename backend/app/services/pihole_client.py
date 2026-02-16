import os
import httpx
import json

LOG_PATH = "/var/log/home_lab/pihole-client.log"


class PiholeClient:
    def __init__(self, base_url: str = "http://pihole", api_token: str = None):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token or os.getenv('PIHOLE_API_TOKEN')
        self.client = httpx.Client(timeout=10.0)
        # best-effort: ensure log directory exists to avoid failures when writing logs
        try:
            os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        except Exception:
            pass

    def _endpoint(self, path: str = '/admin/api.php') -> str:
        return f"{self.base_url}{path}"

    def add_a_record(self, hostname: str, ip: str):
        """Add or update an A record in Pi-hole. This implementation calls the Pi-hole admin API.
        The exact API will depend on Pi-hole version; callers should handle returned dicts.
        """
        params = {"action": "add", "type": "A", "name": hostname, "ip": ip}
        if self.api_token:
            params['token'] = self.api_token
        try:
            r = self.client.get(self._endpoint('/admin/api.php'), params=params)
            try:
                with open(LOG_PATH, 'a', encoding='utf-8') as f:
                    f.write(json.dumps({"action": "add_a_record", "params": params, "status": r.status_code}) + "\n")
            except Exception:
                pass
            return r.json() if r.status_code == 200 else {"error": r.text}
        except Exception as e:
            try:
                with open(LOG_PATH, 'a', encoding='utf-8') as f:
                    f.write(json.dumps({"action": "add_a_record", "error": str(e)}) + "\n")
            except Exception:
                pass
            return {"error": str(e)}

    def delete_record(self, hostname: str):
        params = {"action": "delete", "name": hostname}
        if self.api_token:
            params['token'] = self.api_token
        try:
            r = self.client.get(self._endpoint('/admin/api.php'), params=params)
            try:
                with open(LOG_PATH, 'a', encoding='utf-8') as f:
                    f.write(json.dumps({"action": "delete_record", "params": params, "status": r.status_code}) + "\n")
            except Exception:
                pass
            return r.json() if r.status_code == 200 else {"error": r.text}
        except Exception as e:
            try:
                with open(LOG_PATH, 'a', encoding='utf-8') as f:
                    f.write(json.dumps({"action": "delete_record", "error": str(e)}) + "\n")
            except Exception:
                pass
            return {"error": str(e)}
