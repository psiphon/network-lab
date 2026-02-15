#!/usr/bin/env bash
set -euo pipefail

# Simple WireGuard server setup helper (idempotent-ish)
if [ "$EUID" -ne 0 ]; then
  echo "Run as root"
  exit 1
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$ROOT/wireguard/output"
mkdir -p "$OUT"

sysctl -w net.ipv4.ip_forward=1
if command -v sysctl >/dev/null 2>&1; then
  echo 'net.ipv4.ip_forward=1' > /etc/sysctl.d/99-wireguard.conf
fi

WG_IF=${1:-wg0}
SERVER_CONF="$OUT/server.conf"

if [ ! -f "$SERVER_CONF" ]; then
  echo "No server.conf found in $OUT. Please generate with generate_server_and_client.sh first." && exit 1
fi

echo "Bringing up WireGuard interface $WG_IF from $SERVER_CONF"
wg-quick down "$SERVER_CONF" >/dev/null 2>&1 || true
wg-quick up "$SERVER_CONF"

echo "Adding NAT for WireGuard clients (masquerade on default route)"
iptables -t nat -C POSTROUTING -o eth0 -j MASQUERADE 2>/dev/null || \
  iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE

echo "WireGuard server started. Ensure firewall rules and Endpoint in client conf are correct."
