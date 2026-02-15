#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTDIR="$ROOT/infrastructure/certs"
mkdir -p "$OUTDIR"

DOMAIN=${1:-home-lab.local}
KEY="$OUTDIR/$DOMAIN.key.pem"
CERT="$OUTDIR/$DOMAIN.crt.pem"

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout "$KEY" -out "$CERT" -subj "/CN=$DOMAIN"

echo "Generated cert: $CERT and key: $KEY"
