#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="$ROOT/pi-hole/etc-dnsmasq.d"
mkdir -p "$OUT_DIR"

# Default to Google DNS as upstreams
UP1=${1:-8.8.8.8}
UP2=${2:-8.8.4.4}

CONF_FILE="$OUT_DIR/02-upstreams.conf"
cat > "$CONF_FILE" <<EOF
# Upstream DNS servers
server=$UP1
server=$UP2
EOF

echo "Wrote $CONF_FILE with upstreams $UP1 and $UP2"

# Try to restart pihole container if Docker is available
if command -v docker >/dev/null 2>&1; then
  if docker ps --format '{{.Names}}' | grep -q '^pihole$'; then
    echo "Restarting pihole container to apply upstreams"
    docker restart pihole || true
  else
    echo "pihole container not running. Run 'docker compose up -d pihole'" 
  fi
else
  echo "Docker not available; please restart Pi-hole service or container to apply upstreams."
fi
