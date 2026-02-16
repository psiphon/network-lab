import httpx
import os
import json

LOG_PATH = "/var/log/home_lab/kea-client.log"


class KeaClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8080"):
        self.base_url = base_url
        self.client = httpx.Client(base_url=self.base_url, timeout=5.0)

    def list_leases(self):
        # Try control-agent leases-get forwarded to dhcp4; if unsupported, fall back to reading static reservations
        try:
            r = self.client.post("/commands", json={"command": "leases-get", "service": ["dhcp4"]})
            if r.status_code == 200:
                resp = r.json()
                # expected shape: [ { "arguments": { "leases": [...] }, "result": 0 } ]
                if isinstance(resp, list) and resp and isinstance(resp[0], dict) and resp[0].get("result") == 0:
                    args = resp[0].get("arguments", {})
                    if "leases" in args:
                        return args["leases"]
                    return resp
            # if we get here, leases-get is not supported or returned unexpected result -> fallthrough to fallback
        except Exception:
            pass

        # Fallback: return configured static reservations from Dhcp4 config (not dynamic leases)
        try:
            r2 = self.client.post("/commands", json={"command": "config-get", "service": ["dhcp4"], "arguments": {}})
            if r2.status_code == 200:
                cfg = r2.json()
                if isinstance(cfg, list) and cfg and isinstance(cfg[0], dict):
                    dhcp4 = cfg[0].get("arguments", {}).get("Dhcp4", {})
                    reservations = []
                    for subnet in dhcp4.get("subnet4", []):
                        for r_item in subnet.get("reservations", []):
                            reservations.append({
                                "hw-address": r_item.get("hw-address"),
                                "ip-address": r_item.get("ip-address"),
                                "hostname": r_item.get("hostname")
                            })
                    return reservations
            return {"error": "leases-get not supported and failed to read reservations"}
        except Exception as e:
            return {"error": str(e)}

    def reserve_static_lease(self, mac: str, ip: str, hostname: str):
        """
        Add a static reservation by updating the DHCP server configuration via config-get -> config-test -> config-set.
        """
        import ipaddress

        # fetch current dhcp4 configuration
        try:
            r = self.client.post("/commands", json={"command": "config-get", "service": ["dhcp4"], "arguments": {}})
            if r.status_code != 200:
                return {"error": r.text}
            cfg = r.json()[0]["arguments"]["Dhcp4"]
        except Exception as e:
            return {"error": str(e)}

        # find subnet containing the requested IP
        try:
            ip_addr = ipaddress.ip_address(ip)
        except Exception as e:
            return {"error": f"invalid ip: {e}"}

        subnet_idx = None
        for idx, subnet in enumerate(cfg.get("subnet4", [])):
            try:
                net = ipaddress.ip_network(subnet.get("subnet"))
                if ip_addr in net:
                    subnet_idx = idx
                    break
            except Exception:
                continue

        if subnet_idx is None:
            return {"error": f"IP {ip} not in any configured subnet"}

        # ensure reservations list exists
        if "reservations" not in cfg["subnet4"][subnet_idx]:
            cfg["subnet4"][subnet_idx]["reservations"] = []

        # check for duplicates
        for r_item in cfg["subnet4"][subnet_idx]["reservations"]:
            if r_item.get("hw-address") == mac or r_item.get("ip-address") == ip:
                return {"error": "reservation already exists"}

        new_res = {"hw-address": mac, "ip-address": ip, "hostname": hostname}
        cfg["subnet4"][subnet_idx]["reservations"].append(new_res)

        # test configuration
        test_payload = {"command": "config-test", "service": ["dhcp4"], "arguments": {"Dhcp4": cfg}}
        try:
            r_test = self.client.post("/commands", json=test_payload)
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps({"action": "reservation4-add", "payload": test_payload, "status": r_test.status_code}) + "\n")
            if r_test.status_code != 200:
                return {"error": r_test.text}
            test_json = r_test.json()
            if isinstance(test_json, list) and test_json and test_json[0].get("result") != 0:
                return {"error": test_json[0].get("text", "config-test failed")}
        except Exception as e:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps({"action": "reservation4-add", "error": str(e)}) + "\n")
            return {"error": str(e)}

        # apply configuration
        set_payload = {"command": "config-set", "service": ["dhcp4"], "arguments": {"Dhcp4": cfg}}
        try:
            r_set = self.client.post("/commands", json=set_payload)
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps({"action": "reservation4-add", "payload": set_payload, "status": r_set.status_code}) + "\n")
            return r_set.json() if r_set.status_code == 200 else {"error": r_set.text}
        except Exception as e:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps({"action": "reservation4-add", "error": str(e)}) + "\n")
            return {"error": str(e)}

    def delete_reservation(self, mac: str = None, ip: str = None):
        """Delete a reservation by hardware address or IP by modifying configuration via config-get/config-test/config-set."""
        if not mac and not ip:
            return {"error": "mac or ip required"}

        try:
            r = self.client.post("/commands", json={"command": "config-get", "service": ["dhcp4"], "arguments": {}})
            if r.status_code != 200:
                return {"error": r.text}
            cfg = r.json()[0]["arguments"]["Dhcp4"]
        except Exception as e:
            return {"error": str(e)}

        found = False
        for subnet in cfg.get("subnet4", []):
            res_list = subnet.get("reservations", [])
            for existing in list(res_list):
                if (mac and existing.get("hw-address") == mac) or (ip and existing.get("ip-address") == ip):
                    res_list.remove(existing)
                    subnet["reservations"] = res_list
                    found = True
                    break
            if found:
                break

        if not found:
            return {"error": "reservation not found"}

        # test configuration
        test_payload = {"command": "config-test", "service": ["dhcp4"], "arguments": {"Dhcp4": cfg}}
        try:
            r_test = self.client.post("/commands", json=test_payload)
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps({"action": "reservation4-del", "payload": test_payload, "status": r_test.status_code}) + "\n")
            if r_test.status_code != 200:
                return {"error": r_test.text}
            test_json = r_test.json()
            if isinstance(test_json, list) and test_json and test_json[0].get("result") != 0:
                return {"error": test_json[0].get("text", "config-test failed")}
        except Exception as e:
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps({"action": "reservation4-del", "error": str(e)}) + "\n")
            return {"error": str(e)}

        # apply configuration
        set_payload = {"command": "config-set", "service": ["dhcp4"], "arguments": {"Dhcp4": cfg}}
        try:
            r_set = self.client.post("/commands", json=set_payload)
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps({"action": "reservation4-del", "payload": set_payload, "status": r_set.status_code}) + "\n")
            if r_set.status_code == 200:
                # normalize success response to a dict so callers can check for error easily
                return {"result": r_set.json()}
            return {"error": r_set.text}
        except Exception as e:
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(json.dumps({"action": "reservation4-del", "error": str(e)}) + "\n")
            return {"error": str(e)}
