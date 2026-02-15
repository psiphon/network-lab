# Security hardening notes

- Bind management UI and API only to the WireGuard interface or localhost. Use the `HOST_INTERFACE` environment variable or bind explicitly in `docker-compose.yml` for management services.
- Use TLS for any exposed management endpoints. For internal VPN-only access, self-signed certificates are acceptable; for any internet-facing endpoints use a trusted CA or ACME.

## Firewall recommendations

- Allow UDP 67/68 on the LAN interface for DHCP (Kea).
- Allow TCP/UDP 53 on the LAN interface for DNS (Pi-hole).
- Restrict management ports (backend/frontend) to the WireGuard interface and VPN clients only.

## Notes

- Test firewall rules in a maintenance window and ensure console-based rollback is available.
