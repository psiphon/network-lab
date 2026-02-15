# Operational Runbook

## Before you start
- Ensure you have console access to your router and backup network credentials.
- Run `./scripts/bootstrap.sh --yes` on the Ubuntu gateway and verify services start.

## Verify Pi-hole connectivity
- Ensure `PIHOLE_API_TOKEN` is set in `infrastructure/.env` and run:

```bash
export PIHOLE_API_TOKEN=...
python3 scripts/pihole_verify.py
```

## Logs backup
- The bootstrap installs a daily systemd timer `home-lab-log-backup.timer` that archives `/var/log/home_lab` into `infrastructure/logbackups`.

## DHCP switch checklist
- [ ] Confirm Kea config in `kea/config/kea-dhcp4.json` matches your LAN subnet and pools.
- [ ] Ensure `infrastructure/.env` contains `PIHOLE_API_TOKEN`, `KEA_*` values, and `LOG_DIR` is configured.
- [ ] Validate backup of `/var/log/home_lab` is working (`/usr/local/bin/backup-home-lab-logs.sh`).
- [ ] Schedule maintenance window and inform users.
- [ ] Disable DHCP on your router (keep console access open).
- [ ] Start the stack: `docker compose up -d` on the gateway and monitor logs.
- [ ] Verify several client devices obtain leases and DNS resolution works.

### Rollback

- Bring Kea down: `docker compose down` (or `systemctl stop home-lab.service`) and re-enable router DHCP. Restore router config from backup if needed.

## Backup & restore

- Backups are created under `/var/backups/home_lab` by the scheduled systemd timer (if enabled).
- To restore: `tar -xzf /var/backups/home_lab/home_lab-logs-<date>.tar.gz -C /` and inspect `/var/log/home_lab`.

