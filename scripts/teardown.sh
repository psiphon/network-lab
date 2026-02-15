#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PURGE=0
YES=0

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --purge) PURGE=1; shift;;
    --yes) YES=1; shift;;
    *) shift;;
  esac
done

if [ "$EUID" -ne 0 ]; then
  echo "Run as root" >&2; exit 1
fi

echo "Stopping docker compose stack"
cd "$ROOT"
docker compose down || true

echo "Disabling systemd service"
systemctl disable --now home-lab.service || true
rm -f /etc/systemd/system/home-lab.service || true
systemctl daemon-reload || true

if [ "$PURGE" -eq 1 ]; then
  echo "Purging volumes and images"
  docker volume prune -f || true
  docker image prune -af || true
  echo "Removing logrotate policy"
  rm -f /etc/logrotate.d/home_lab || true
fi

echo "Teardown complete"
