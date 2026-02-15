# Usage

This document explains runtime usage of the system.

Starting the stack

```bash
sudo ./scripts/bootstrap.sh
docker compose up -d
```

Access

- Backend API: `http://127.0.0.1:8000` (binds to localhost by default; access via WireGuard/VPN)
- Frontend: `http://127.0.0.1:3000`

Reserve a lease (example)

```bash
curl -X POST http://127.0.0.1:8000/api/dhcp/reserve -H 'Content-Type: application/json' -d '{"hostname":"printer","mac":"AA:BB:CC:DD:EE:FF","ip":"10.0.0.50"}'
```

Orchestration (example)

Use a client (mobile browser or app) to send text commands. For voice input, use Android voice typing to enter the command text and submit it.

```bash
curl -X POST http://127.0.0.1:8000/api/orchestrate -H 'Content-Type: application/json' -d '{"text":"Find printer and assign 10.0.0.50","source":"phone","actor":"psiph"}'
```

Logs & audit

- Audit logs are at `/var/log/home_lab` and rotated daily with 14-day retention.
