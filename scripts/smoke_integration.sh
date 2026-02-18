#!/usr/bin/env bash
set -euo pipefail

BASE_URL=${BASE_URL:-http://127.0.0.1:8000}

for i in $(seq 1 30); do
  if curl -sSf "$BASE_URL/api/status" >/dev/null 2>&1; then
    echo "Backend ready"
    exit 0
  fi
  sleep 2
done

echo "Backend did not become ready" >&2
exit 2
