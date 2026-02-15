#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="$ROOT_DIR/wireguard/output"
mkdir -p "$OUT_DIR"

CLIENT_NAME=${1:-client}
WG_IF=${WG_IF:-wg0}
SERVER_PORT=${SERVER_PORT:-51820}
SERVER_NET=${SERVER_NET:-10.0.100.0/24}
SERVER_ADDR=${SERVER_ADDR:-10.0.100.1}
CLIENT_ADDR=${CLIENT_ADDR:-10.0.100.2}

echo "Generating WireGuard server and client configs (output: $OUT_DIR)"

# generate keys
SERVER_PRIV=$(wg genkey)
SERVER_PUB=$(echo "$SERVER_PRIV" | wg pubkey)
CLIENT_PRIV=$(wg genkey)
CLIENT_PUB=$(echo "$CLIENT_PRIV" | wg pubkey)

SERVER_CONF="$OUT_DIR/server.conf"
CLIENT_CONF="$OUT_DIR/${CLIENT_NAME}.conf"

cat > "$SERVER_CONF" <<EOF
[Interface]
Address = ${SERVER_ADDR}/24
ListenPort = ${SERVER_PORT}
PrivateKey = ${SERVER_PRIV}

# Client peer configs follow
[Peer]
PublicKey = ${CLIENT_PUB}
AllowedIPs = ${CLIENT_ADDR}/32
EOF

cat > "$CLIENT_CONF" <<EOF
[Interface]
PrivateKey = ${CLIENT_PRIV}
Address = ${CLIENT_ADDR}/24

[Peer]
PublicKey = ${SERVER_PUB}
Endpoint = <SERVER_PUBLIC_IP_OR_HOST>:${SERVER_PORT}
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
EOF

echo "Generated: $SERVER_CONF and $CLIENT_CONF"

# generate QR if qrencode installed
if command -v qrencode >/dev/null 2>&1; then
  qrfile="$OUT_DIR/${CLIENT_NAME}.png"
  cat "$CLIENT_CONF" | qrencode -o "$qrfile" -s 6
  echo "Generated QR for client at: $qrfile"
fi

echo "WireGuard config generation complete. Edit server.conf to set Endpoint/public IP and bring up interface." 
