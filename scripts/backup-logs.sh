#!/usr/bin/env bash
set -euo pipefail

LOG_DIR=${LOG_DIR:-/var/log/home_lab}
BACKUP_DIR=${BACKUP_DIR:-/var/backups/home_lab}
RETENTION_DAYS=${RETENTION_DAYS:-14}

mkdir -p "$BACKUP_DIR"

ts=$(date +%F-%H%M%S)
# create a compressed tarball of the log directory
# use tar -C / so absolute paths inside LOG_DIR work
tar -czf "$BACKUP_DIR/home_lab-logs-$ts.tar.gz" -C / "${LOG_DIR#/}" || exit 1

# prune old backups
find "$BACKUP_DIR" -type f -mtime +"$RETENTION_DAYS" -delete
