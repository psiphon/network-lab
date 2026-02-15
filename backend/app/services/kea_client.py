import httpx
import os
import json

LOG_PATH = "/var/log/home_lab/kea-client.log"


class KeaClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8080"):
        self.base_url = base_url
        self.client = httpx.Client(base_url=self.base_url, timeout=5.0)

    def list_leases(self):
        try:
            r = self.client.post("/commands", json={"command": "leases-get"})
            if r.status_code == 200:
                return r.json()
            return {"error": r.text}
        except Exception as e:
            return {"error": str(e)}

    def reserve_static_lease(self, mac: str, ip: str, hostname: str):
        # sample Kea command payload to create a reservation
        payload = {
            "command": "reservation4-add",
            "service": ["dhcp4"],
            "arguments": {
                "hw-address": mac,
                "ip-address": ip,
                "hostname": hostname
            }
        }
        try:
            r = self.client.post("/commands", json=payload)
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps({"action": "reservation4-add", "payload": payload, "status": r.status_code}) + "\n")
            return r.json() if r.status_code == 200 else {"error": r.text}
        except Exception as e:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps({"action": "reservation4-add", "error": str(e)}) + "\n")
            return {"error": str(e)}

    def delete_reservation(self, mac: str = None, ip: str = None):
        """Delete a reservation by hardware address or IP. Returns Kea response or error dict."""
        if not mac and not ip:
            return {"error": "mac or ip required"}
        payload = {
            "command": "reservation4-del",
            "service": ["dhcp4"],
            "arguments": {}
        }
        if mac:
            payload['arguments']['hw-address'] = mac
        if ip:
            payload['arguments']['ip-address'] = ip

        try:
            r = self.client.post('/commands', json=payload)
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps({"action": "reservation4-del", "payload": payload, "status": r.status_code}) + "\n")
            return r.json() if r.status_code == 200 else {"error": r.text}
        except Exception as e:
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps({"action": "reservation4-del", "error": str(e)}) + "\n")
            return {"error": str(e)}
