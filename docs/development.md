# Development guide

This document describes how to develop and iterate on the backend, frontend, and ML integrations.

Repository layout

- `docker-compose.yml` - main compose file to run services (run on Ubuntu host with host networking)
- `backend/` - FastAPI backend, plugin registry, orchestrator
- `frontend/` - React dashboard
- `kea/` - Kea DHCP configuration
- `infrastructure/` - env examples, logrotate policy, logs mount
- `scripts/` - `bootstrap.sh` and `teardown.sh`

Running locally (on Ubuntu host)

1. Copy env and edit `infrastructure/.env`.
2. Bootstrap host (installs Docker, creates logs dir, installs logrotate policy):

```bash
sudo ./scripts/bootstrap.sh
```

3. Start services:

```bash
docker compose up -d
```

4. Backend development:

```bash
# inside backend/
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

5. Frontend development:

```bash
cd frontend
yarn install
yarn start
```

Notes on LLM

- The orchestrator expects `LLM_ENDPOINT` in environment. The default points to `127.0.0.1` port defined in `docker-compose.yml`.
- The orchestrator currently sends a short prompt and expects the model to reply with JSON. Improve prompts and add robust parsing as needed.

- The orchestrator currently sends a short prompt and expects the model to reply with JSON when a tool call is required. The backend enforces basic rate-limiting controlled by `RATE_LIMIT_PER_MINUTE` (see `infrastructure/.env.example`). For production replace the in-memory limiter with Redis-backed rate limiting.

- Pi-hole admin API: set `PIHOLE_API_TOKEN` in `infrastructure/.env` to secure Pi-hole API calls. The `PiholeClient` will include the token when present.

Chat UI & streaming

- The project provides a `/api/chat/` endpoint which streams model output back to the client. The React frontend includes a `ChatPanel` component that posts text and reads streamed chunks to display assistant responses and tool results.
- Tool results are streamed after a separator `==TOOL_RESULT==` and encoded as JSON. The frontend will parse that JSON and show the tool result.

Note: voice-to-text is intentionally omitted — use Android voice typing or other client-side text input to send commands to the orchestrator.

Host networking and privileges

- Because `kea` and `pihole` run with `network_mode: host`, the Ubuntu host must run the compose stack directly (not inside restrictive containers) and the process must have permission to bind to UDP ports 67/68 and TCP/UDP 53. The host should be dedicated or have careful firewall rules to avoid conflicts.
- The bootstrap script installs a systemd `home-lab.service` that uses `docker compose up -d` on boot. Running the stack on the host gateway will allow DHCP/DNS services to be authoritative for the LAN.
- When replacing router DHCP, ensure you have console access to the router in case rollback is needed.

Binding management UI/API to VPN interface and TLS

- For management-only access, bind the backend and frontend management endpoints to the WireGuard interface or `localhost` and expose the UI only via the VPN. In `docker-compose.yml` set the backend `ports` or service binding to the gateway IP or use `HOST_INTERFACE` env-driven binding. Ensure TLS termination is used for any exposed endpoints. The project includes notes and a TODO to automate certificate generation; for production use a trusted internal CA or ACME on a management network.

SELinux and `/var/log` mounts

- If deploying on Fedora or SELinux-enabled hosts, ensure the `/var/log/home_lab` mountpoint has appropriate SELinux labels so container processes can write logs. Example:

```bash
semanage fcontext -a -t container_file_t "/var/log/home_lab(/.*)?"
restorecon -Rv /var/log/home_lab
```

Log backup

- The bootstrap installs a `logrotate` policy, but for longer retention consider adding an automated backup (rsync/tar to remote storage) via a systemd timer or cron job. This is included as a TODO to implement an optional backup in `scripts/`.
