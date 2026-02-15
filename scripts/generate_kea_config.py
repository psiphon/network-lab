#!/usr/bin/env python3
"""Generate `kea-dhcp4.json` from environment variables.

Environment variables:
- KEA_SUBNET: e.g. 192.168.1.0/24
- KEA_POOL_START: e.g. 192.168.1.100
- KEA_POOL_END: e.g. 192.168.1.200
- KEA_ROUTER: gateway IP e.g. 192.168.1.1
- KEA_CONFIG_PATH: path to write config (default: kea/config/kea-dhcp4.json)
- KEA_DB_TYPE: 'memfile' (default) or 'mysql'
- KEA_LEASE_PATH: path for memfile lease DB (default: /var/lib/kea/kea-leases4.csv)
- KEA_MYSQL_HOST / KEA_MYSQL_PORT / KEA_MYSQL_DB / KEA_MYSQL_USER / KEA_MYSQL_PASSWORD
- KEA_CONTROL_HOST / KEA_CONTROL_PORT: control agent binding (defaults keep 127.0.0.1:8080)
"""
import os
import json
from pathlib import Path


def main():
    subnet = os.getenv('KEA_SUBNET', '10.0.0.0/24')
    pool_start = os.getenv('KEA_POOL_START', '10.0.0.100')
    pool_end = os.getenv('KEA_POOL_END', '10.0.0.200')
    router = os.getenv('KEA_ROUTER', '10.0.0.1')
    out = os.getenv('KEA_CONFIG_PATH', 'kea/config/kea-dhcp4.json')

    db_type = os.getenv('KEA_DB_TYPE', 'memfile').lower()
    lease_path = os.getenv('KEA_LEASE_PATH', '/var/lib/kea/kea-leases4.csv')
    mysql_host = os.getenv('KEA_MYSQL_HOST')
    mysql_port = int(os.getenv('KEA_MYSQL_PORT', '3306')) if os.getenv('KEA_MYSQL_PORT') else None
    mysql_db = os.getenv('KEA_MYSQL_DB')
    mysql_user = os.getenv('KEA_MYSQL_USER')
    mysql_password = os.getenv('KEA_MYSQL_PASSWORD')

    control_host = os.getenv('KEA_CONTROL_HOST', '127.0.0.1')
    control_port = int(os.getenv('KEA_CONTROL_PORT', '8080'))

    cfg = {
        "Dhcp4": {
            "interfaces-config": {"interfaces": ["*"]},
            "lease-database": {},
            "valid-lifetime": 3600,
            "renew-timer": 600,
            "rebind-timer": 1200,
            "subnet4": [
                {
                    "subnet": subnet,
                    "pools": [{"pool": f"{pool_start} - {pool_end}"}],
                    "option-data": [{"name": "routers", "data": router}]
                }
            ],
            "control-socket": {"socket-type": "unix", "socket-path": "/tmp/kea-admin.sock"}
        },
        "Logging": {"loggers": [{"name": "kea", "output_options": [{"output": "/var/log/home_lab/kea.log"}], "severity": "INFO"}]},
        "ControlAgent": {"http-host": control_host, "http-port": control_port}
    }

    # populate lease-database based on requested type
    if db_type == 'mysql':
        if not (mysql_host and mysql_db and mysql_user and mysql_password):
            raise SystemExit('KEA_DB_TYPE=mysql requires KEA_MYSQL_HOST, KEA_MYSQL_DB, KEA_MYSQL_USER and KEA_MYSQL_PASSWORD')
        ld = {
            "type": "mysql",
            "name": mysql_db,
            "user": mysql_user,
            "password": mysql_password,
            "host": mysql_host
        }
        if mysql_port:
            ld['port'] = mysql_port
        cfg['Dhcp4']['lease-database'] = ld
    else:
        cfg['Dhcp4']['lease-database'] = {"type": "memfile", "persist": True, "name": lease_path}

    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, indent=2))
    print(f"Wrote Kea config to {p.resolve()}")


if __name__ == '__main__':
    main()
