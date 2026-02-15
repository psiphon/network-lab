# Home Lab — DHCP/DNS voice-managed lab

This repository contains a starter scaffold for an on-premise home lab that provides DHCP (Kea), DNS (Pi-hole), a FastAPI-based management backend, a React dashboard, and GPU-backed local ML services for LLM. Voice input is provided via client-side voice typing (e.g., Android voice typing) which submits text to the orchestrator.

Quick start (on Ubuntu server):

1. Copy and edit environment:

```bash
cp infrastructure/.env.example infrastructure/.env
# edit values
```

2. Bootstrap host (run as root):

```bash
sudo ./scripts/bootstrap.sh
```

3. View backend at `http://127.0.0.1:8000` (use WireGuard/VPN for remote access)

Notes:
- The `docker-compose.yml` uses `network_mode: host` for DHCP/DNS containers — run this on a dedicated Ubuntu host which will act as the LAN gateway.
- Audit logs are written to `/var/log/home_lab` and rotated daily with 14-day retention.
