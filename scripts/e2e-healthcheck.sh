#!/usr/bin/env bash
set -euo pipefail

# Default base URLs (override with env vars)
BACKEND_BASE=${BACKEND_URL:-http://127.0.0.1:8000}
FRONTEND_BASE=${FRONTEND_URL:-http://127.0.0.1:3000}

# Endpoints to check (override with env vars)
BACKEND_ENDPOINT=${BACKEND_ENDPOINT:-$BACKEND_BASE/api/status}
FRONTEND_ENDPOINT=${FRONTEND_ENDPOINT:-$FRONTEND_BASE/}

RETRIES=${RETRIES:-30}
SLEEP=${SLEEP:-2}

for i in $(seq 1 $RETRIES); do
  if curl -sSf "$BACKEND_ENDPOINT" >/dev/null 2>&1 && curl -sSf "$FRONTEND_ENDPOINT" >/dev/null 2>&1; then
    echo "Services ready"
    exit 0
  fi
  sleep $SLEEP
done

echo "Services did not become ready" >&2
exit 2
