#!/usr/bin/env python3
"""
Simple Kea DHCP reservation tool using the Kea Control Agent HTTP API.

Usage:
  scripts/kea_reserve.py <MAC> <IP> [HOSTNAME] [SUBNET_ID] [CTRL_HOST] [CTRL_PORT]

Examples:
  ./scripts/kea_reserve.py 00:11:22:33:44:55 192.168.3.150 myhost 1

This script uses only the Python standard library and posts a JSON command
("host-reservation4-add") to the Kea control agent (default http://127.0.0.1:8080/).
"""
import sys
import json
import urllib.request
import urllib.error


def usage():
    print("Usage: {} <MAC> <IP> [HOSTNAME] [SUBNET_ID] [CTRL_HOST] [CTRL_PORT]".format(sys.argv[0]))
    sys.exit(2)


def main():
    if len(sys.argv) < 3:
        usage()

    mac = sys.argv[1]
    ip = sys.argv[2]
    hostname = sys.argv[3] if len(sys.argv) > 3 else None
    subnet_id = None
    if len(sys.argv) > 4 and sys.argv[4]:
        try:
            subnet_id = int(sys.argv[4])
        except ValueError:
            # Kea expects integer subnet-id; warn and ignore invalid values
            print("Warning: subnet-id must be an integer; ignoring", file=sys.stderr)
            subnet_id = None

    ctrl_host = sys.argv[5] if len(sys.argv) > 5 else "127.0.0.1"
    try:
        ctrl_port = int(sys.argv[6]) if len(sys.argv) > 6 else 8080
    except ValueError:
        print("Warning: ctrl_port must be integer; using default 8080", file=sys.stderr)
        ctrl_port = 8080

    reservation = {"hw-address": mac, "ip-address": ip}
    if hostname:
        reservation["hostname"] = hostname
    if subnet_id is not None:
        reservation["subnet-id"] = subnet_id

    payload = {"command": "host-reservation4-add", "arguments": {"reservation": reservation}}
    data = json.dumps(payload).encode("utf-8")
    url = f"http://{ctrl_host}:{ctrl_port}/"
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})

    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode('utf-8')
            print(body)
    except urllib.error.HTTPError as e:
        # Print server error message if available
        try:
            print(e.read().decode('utf-8'), file=sys.stderr)
        except Exception:
            print(f"HTTP error: {e.code}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print("Error:", e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
