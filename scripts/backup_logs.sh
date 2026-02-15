#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTDIR="$ROOT/infrastructure/logbackups"
mkdir -p "$OUTDIR"

TS=$(date -u +%Y%m%dT%H%M%SZ)
ARCHIVE="$OUTDIR/home_lab-logs-$TS.tar.gz"

echo "Backing up /var/log/home_lab to $ARCHIVE"
tar -czf "$ARCHIVE" -C /var/log home_lab || {
  echo "Failed to create archive" >&2
  exit 1
}

echo "Backup complete"
