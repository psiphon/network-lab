#!/usr/bin/env bash
set -euo pipefail

# Create log directory for home_lab services and set ownership
# Usage: scripts/setup_log_dirs.sh [uid] [gid]

UID=${1:-${HOME_LAB_LOG_UID:-1000}}
GID=${2:-${HOME_LAB_LOG_GID:-1000}}

LOG_DIR=${LOG_DIR:-/var/log/home_lab}

mkdir -p "$LOG_DIR"
chown -R "$UID":"$GID" "$LOG_DIR"
chmod 0755 "$LOG_DIR"

if command -v chcon >/dev/null 2>&1; then
  # If SELinux is enabled, set a permissive label for container logs
  # This is safe for typical deployments; operators may choose a stricter label
  chcon -R -t var_log_t "$LOG_DIR" || true
fi

echo "Created $LOG_DIR with owner ${UID}:${GID}"
