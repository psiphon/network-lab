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
  # Backend: save response and verify expected content if provided
  backend_ok=1
  if curl -sS -m 5 -f "$BACKEND_ENDPOINT" -o /tmp/e2e_backend.$$; then
    if [ -n "${BACKEND_EXPECT:-}" ]; then
      if grep -qF -- "$BACKEND_EXPECT" /tmp/e2e_backend.$$; then
        backend_ok=0
      fi
    else
      # default: require non-empty body
      if [ -s /tmp/e2e_backend.$$ ]; then
        backend_ok=0
      fi
    fi
  fi

  # Frontend: save response and verify expected content if provided
  frontend_ok=1
  if curl -sS -m 5 -f "$FRONTEND_ENDPOINT" -o /tmp/e2e_frontend.$$; then
    if [ -n "${FRONTEND_EXPECT:-}" ]; then
      if grep -qF -- "$FRONTEND_EXPECT" /tmp/e2e_frontend.$$; then
        frontend_ok=0
      fi
    else
      # default: look for HTML
      if grep -qiE '<!doctype|<html' /tmp/e2e_frontend.$$; then
        frontend_ok=0
      fi
    fi
  fi

  if [ "$backend_ok" -eq 0 ] && [ "$frontend_ok" -eq 0 ]; then
    echo "Services ready"
    rm -f /tmp/e2e_backend.$$ /tmp/e2e_frontend.$$ || true
    exit 0
  fi

  sleep $SLEEP
done

echo "Services did not become ready (backend_ok=${backend_ok:-1} frontend_ok=${frontend_ok:-1})" >&2
rm -f /tmp/e2e_backend.$$ /tmp/e2e_frontend.$$ || true
exit 2
