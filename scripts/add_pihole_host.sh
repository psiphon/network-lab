#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="$ROOT/pi-hole/etc-dnsmasq.d"
mkdir -p "$OUT_DIR"
FILE="$OUT_DIR/01-custom-hosts.conf"

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <ip> <hostname> [<hostname2> ...]" >&2
  exit 2
fi

IP="$1"
shift

tmp="$(mktemp)"
if [ -f "$FILE" ]; then
  cp "$FILE" "$tmp"
else
  : > "$tmp"
fi

for name in "$@"; do
  # remove any existing lines containing this hostname (fixed-string)
  grep -v -F "$name" "$tmp" > "${tmp}.new" || true
  mv "${tmp}.new" "$tmp"
  echo "$IP $name" >> "$tmp"
done

mv "$tmp" "$FILE"

echo "Wrote $FILE"

# Try to restart pihole container if Docker is available
if command -v docker >/dev/null 2>&1; then
  if docker ps --format '{{.Names}}' | grep -q '^pihole$'; then
    echo "Restarting pihole container to apply hosts"
    docker restart pihole || true
  else
    echo "pihole container not running. Run 'docker compose up -d pihole'"
  fi
else
  echo "Docker not available; please restart Pi-hole service or container to apply hosts."
fi
