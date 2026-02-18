# Kea + Pi-hole + Backend Integration — Postmortem & Setup Guide

This document explains what was changed to fix the backend /api/dhcp/reserve flow (Pi-hole errors and Kea control-agent connectivity), why those changes were necessary, and how to set up and troubleshoot the system in the future.

---

## Summary / Root Cause

- Symptoms: POST to the backend endpoint /api/dhcp/reserve returned HTML/error from Pi-hole (or connection resets) instead of a structured Kea response.
- Root causes identified:
  - Backend was pointed at the wrong service/port (requests destined for Kea hit Pi-hole due to host port conflicts or incorrect KEA_REST_URL).
  - Kea control architecture mismatch: DHCP server (kea-dhcp4) exposes a unix domain control socket, and the control HTTP API (kea-ctrl-agent) must be configured to forward commands to that socket.
  - Kea configuration syntax issues (wrong keys, trailing commas, or bad structure) and missing control-agent config caused control-agent to fail to start or to crash on connections.
  - Some Kea runtime expectations (binary paths such as `/usr/local/kea/sbin/kea-lfc`) were not present in the image which led to initialization errors.
  - Kea DHCP server does not support the `reservation4-add` command via the control agent in this image/version; reservations must be managed by updating the configuration (config-get -> config-test -> config-set) or by using supported commands.

---

## What was changed

Files adjusted (summary):

- `docker-compose.yml`
  - Ensured Kea publishes TCP port `8080` (host->container) and moved Pi-hole web UI off `8080` to avoid collisions (e.g. Pi-hole -> `8081`).
- `infrastructure/.env`
  - Set `KEA_REST_URL=http://kea:8080` so the backend talks to the Kea control agent service by Docker service name, not to a hardcoded IP.
- `kea/config/keactrl.conf`
  - Added a minimal keactrl configuration to start kea-dhcp4 and the control agent with pointers to configs.
- `kea/config/kea-dhcp4.json`
  - Fixed JSON syntax, switched to using `socket-name`/`socket-type` in the `control-socket` block, corrected logger placement, and set subnet/pools appropriate to the network (e.g. `192.168.3.0/24`).
- `kea/config/kea-ctrl-agent.json`
  - New control-agent config exposing the HTTP API on `0.0.0.0:8080`, mapping `dhcp4` to the DHCP unix socket (e.g. `/tmp/kea-admin.sock`) and logging to `/var/log/home_lab/kea-ctrl-agent.log`.
- `backend/app/services/kea_client.py`
  - Rewrote reservation logic: instead of calling `reservation4-add` (unsupported), the client now performs `config-get` → mutate `Dhcp4.subnet4[].reservations` → `config-test` → `config-set`.
  - Added logging of requests/responses to `infrastructure/logs/kea-client.log` (in repo: `infrastructure/logs` mounted into containers).
- (Runtime/in-container) created a symlink for `kea-lfc` inside the running Kea container when the image lacked `/usr/local/kea/sbin/kea-lfc`. This change must be made persistent via the image or Dockerfile (see below).

---

## Why the changes fixed the issue

- Pointing backend at `http://kea:8080` ensures requests go to the Kea control agent, not Pi-hole. Moving Pi-hole to a different host port prevented accidental answering of connections intended for Kea.
- Proper `Control-agent` configuration and `control-socket` alignment let the kea-ctrl-agent forward HTTP commands to the running kea-dhcp4 process.
- Fixing Kea JSON and providing a keactrl.conf allowed both the DHCP server and the control agent to start cleanly.
- Because the version/image used does not accept `reservation4-add`, switching the backend to the config-get/config-test/config-set workflow allows reservations to be created and rolled back safely.

---

## Recommended persistent setup steps (what to do when provisioning a new host)

1. Clone repo and copy the environment template:

   ```sh
   cp infrastructure/.env.example infrastructure/.env
   # Edit infrastructure/.env and set PIHOLE_API_TOKEN, PIHOLE_PASSWORD and other required values
   ```

2. Confirm `docker-compose.yml` ports and service names:
   - `kea` service must expose port `8080` when you want host access (mapped in `docker-compose.yml` as `"8080:8080"`).
   - `pihole` should be moved off `8080` if kea uses it; example: `8081:80` for Pi-hole.

3. Ensure `infrastructure/.env` contains:

   ```env
   KEA_REST_URL=http://kea:8080
   KEA_CONTROL_PORT=8080
   # other variables (do not commit secrets)
   ```

4. Persist the kea-lfc fix in the image (recommended):

   - Add a small `Dockerfile` or extend the image to create the missing symlink and/or install missing utilities. Example snippet to put into `kea/Dockerfile`:

     ```Dockerfile
     FROM tr3g0r/kea-dhcp:latest
     RUN mkdir -p /usr/local/kea/sbin \
         && ln -s /usr/local/sbin/kea-lfc /usr/local/kea/sbin/kea-lfc || true
     ```

   - Update `docker-compose.yml` to build the `kea` service from `kea/Dockerfile` and `docker-compose build kea`.

5. Keep the Kea config files under `kea/config/` (tracked in git). Verify the following minimal properties:
   - `kea-dhcp4.json` contains a `control-socket` with `socket-type: unix` and `socket-name: /tmp/kea-admin.sock`.
   - `kea-ctrl-agent.json` contains a `Control-agent` block with `http-host: 0.0.0.0` and `http-port: 8080` plus `control-sockets` mapping to the same socket path.
   - `keactrl.conf` points to these files and enables `ctrl_agent`.

6. Deploy with docker-compose:

   ```sh
   docker-compose up -d --build
   docker ps  # confirm containers running
   ```

7. Verify control agent and Kea are reachable:

   - From host: `curl -sS -X POST http://localhost:8080/commands -H 'Content-Type: application/json' -d '{"command":"list-commands"}'`
   - Expect a JSON result listing available commands.

8. Restart the backend so it picks up env changes / code changes:

   ```sh
   docker restart home-lab-backend
   ```

9. Use the backend REST endpoint to add a reservation (example):

   ```sh
   curl -X POST http://localhost:8000/api/dhcp/reserve \
     -H 'Content-Type: application/json' \
     -d '{"hostname":"myhost","mac":"aa:bb:cc:dd:ee:ff","ip":"192.168.3.10"}'
   ```

   - Delete via: `DELETE http://localhost:8000/api/devices/aa:bb:cc:dd:ee:ff`

---

## Verification & debugging commands

- Check Kea logs and ctrl-agent logs:

  ```sh
  docker logs kea --tail 200
  tail -n 200 infrastructure/logs/kea-ctrl-agent.log
  tail -n 200 infrastructure/logs/kea-client.log
  ```

- Check processes inside container:

  ```sh
  docker exec -it kea ps aux
  docker exec -it kea keactrl status
  ```

- From host test control-agent directly:

  ```sh
  curl -v -X POST http://localhost:8080/commands -H 'Content-Type: application/json' -d '{"command":"config-get","service":["dhcp4"],"arguments":{}}'
  ```

- Inspect the DHCP configuration for reservations after adding via backend:

  ```sh
  curl -sS -X POST http://localhost:8080/commands -H 'Content-Type: application/json' -d '{"command":"config-get","service":["dhcp4"],"arguments":{}}' | jq '.[] .arguments.Dhcp4.subnet4'
  ```

- If you see `Connection reset by peer` or `Connection refused`:
  - Check `keactrl` / control-agent logs (see above).
  - Confirm `keactrl` started the control agent (`keactrl status`) and that `kea-ctrl-agent` process exists.
  - Confirm `docker-proxy` or host port mapping is present (run `ps aux | grep docker-proxy`) and `docker ps` shows ports.

---

## Key caveats and recommendations

- Do not expose the Kea control HTTP API to the public network unless you secure it; prefer binding to the Docker internal network or use firewall rules. If external access is required, enable TLS and auth on the control agent.
- Keep secrets out of Git; use `infrastructure/.env` (gitignored) for PIHOLE API tokens and passwords.
- Prefer baking runtime fixes (like the `kea-lfc` symlink) into a custom `kea` image to avoid manual container changes.
- The backend now manages reservations by mutating configuration. This is safer for the current Kea version but can be slower and requires careful `config-test` usage to avoid invalid configs.

---

## Future improvements

- Add a Dockerfile and `make`/CI job that validates the Kea JSON config with `kea-dhcp4 -t` or equivalent (catch syntax errors before deployment).
- Add a health-check to the `kea` service that hits `/commands` and verifies `status-get` or `list-commands` to ensure control-agent responsiveness.
- Add unit/integration tests for the backend reservation flow (mock Kea control-agent responses) to avoid regressions.

---

If anything in this doc is unclear or you want these steps applied automatically (Dockerfile patch, CI validation, commit of docs), tell me which part to do next and it can be implemented.
