Short status and remaining work to finish the initial deliverables — grouped and prioritized.

Deployment & host prep (high priority)
- [x] Harden bootstrap: add NVIDIA driver + nvidia-container-toolkit installation and GPU checks in bootstrap.sh.  
- [x] Verify docker-compose.yml run on the Ubuntu gateway with `network_mode: host` and document exact host network/privilege requirements in development.md.
- [x] Create WireGuard setup automation and client-generation (keys/QR) under `wireguard/` and integrate into bootstrap.sh.

Core services & configuration
- [x] Finalize and test Kea DHCP config (`kea/config/kea-dhcp4.json`) for your real subnet/gateway and persistency.
- [x] Harden Pi‑hole config and confirm upstreams/forwarding to Google as backup; add Pi‑hole admin token handling (use `infrastructure/.env`).
- [x] Ensure container mounts and file ownership of `/var/log/home_lab` work for Kea/Pi‑hole in the host environment (SELinux notes for Fedora if needed).

Core services & configuration (updated)
- [x] Finalize and test Kea DHCP config (`kea/config/kea-dhcp4.json`) for your real subnet/gateway and persistency.
- [x] Harden Pi‑hole config and confirm upstreams/forwarding to Google as backup; add Pi‑hole admin token handling (use `infrastructure/.env`).
- [x] Ensure container mounts and file ownership of `/var/log/home_lab` work for Kea/Pi‑hole in the host environment (SELinux notes for Fedora if needed).

Backend & API
- [x] Add robust auth/ACL for management API (API keys + WireGuard-only binding); store secrets securely (improve `infrastructure/.env` handling).  
- [x] Add request rate-limiting and stricter input sanitization around `chat`/`orchestrator` endpoints.  
- [x] Add more comprehensive plugin schema validation & safer LLM-output parsing (defend against non-JSON / malicious JSON).

Frontend & UX
- [x] Complete React app (polish `ChatPanel`, device list, reservation forms, DNS table) and add build pipeline artifact in frontend.
- [x] Add confirmation/undo UI for destructive operations (IP reservations, DNS deletions).
- [x] Add mobile-friendly styling and instructions for using Android voice-typing.

Frontend & UX (updated)
- [x] Complete React app (polish `ChatPanel`, device list, reservation forms, DNS table) and add build pipeline artifact in frontend.
- [x] Add confirmation/undo UI for destructive operations (IP reservations, DNS deletions).
- [x] Add mobile-friendly styling and instructions for using Android voice-typing.

LLM & model ops
- [x] Deploy local LLM runtime on GPU (provide model download/placement docs in `ml/README.md`) and validate `ml-llm` container works with the expected `/generate` API.
- [x] Add model-management docs and a small loader script to install recommended models (paths listed in `docker-compose.yml` volumes).

LLM & model ops (updated)
- [x] Deploy local LLM runtime on GPU (provide model download/placement docs in `ml/README.md`) and validate `ml-llm` container works with the expected `/generate` API.
- [x] Add model-management docs and a small loader script to install recommended models (paths listed in `docker-compose.yml` volumes).

Logging, rotation & audit
- [x] Ensure `logrotate` policy is installed by bootstrap and tested on host (verify `/etc/logrotate.d/home_lab`).  
- [x] Add automated backup of `/var/log/home_lab` and retention policy beyond 14 days if needed.

Testing & CI (important)
- [x] Add full-stack integration tests that run containers (Kea, Pi‑hole, backend, mock LLM) and verify DHCP takeover, DNS resolution, and chat-driven reservations.  
- [x] Add frontend E2E tests (Cypress or Playwright) that run against a running dev stack.  
- [x] Add CI workflow (GitHub Actions) to run Python tests and frontend tests on push/PR.

Security & production hardening
- [x] Bind management web UI/API only to localhost/WireGuard interface and document VPN-only access; add TLS cert generation for the frontend (self-signed or internal CA).  
- [x] Review firewall rules and ensure only required ports open on the gateway (UDP 67/68, UDP/TCP 53 on LAN interface; management only on VPN).  
- [x] Add logging/alerting for failed or unexpected tool calls and administrative operations.

Operational docs & runbook
- [x] Complete docs with step-by-step install, WireGuard client setup, model installation, backup & restore, rollback, and a troubleshooting runbook.  
- [x] Add an operational checklist for "switch DHCP from router to Kea" including rollback steps.

Optional but recommended
- Add model-output safety checks and rate limits for tool calls triggered by chat.  
- Add a lightweight web-based mobile client or Home Assistant integration for convenience.  
- Add monitoring (Prometheus + Grafana) for container health and DHCP/DNS metrics.

Immediate next actions I can do now
- [x] Implement bootstrap NVIDIA/toolkit install and WireGuard client generator.
- [x] Add CI workflow (GitHub Actions) that runs the existing tests.
- [x] Create full-stack integration tests that spin up a mock LLM and containerized Kea/Pi‑hole and exercise a chat→tool flow.
