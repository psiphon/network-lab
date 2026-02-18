#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 "$ROOT/scripts/generate_kea_config.py"
echo "Run 'docker compose up -d kea' to apply the new config on the gateway host." 
