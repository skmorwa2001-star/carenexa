#!/usr/bin/env sh
# Writes a consistent (SQLite online backup) copy of the database to ./backups/ on the host.
set -e
mkdir -p backups
STAMP=$(date +%Y%m%d-%H%M%S)
docker compose exec -T app python -c "import sqlite3; s=sqlite3.connect('/data/carenexa.db'); d=sqlite3.connect('/tmp/backup.db'); s.backup(d); d.close(); s.close()"
docker compose exec -T app cat /tmp/backup.db > "backups/carenexa-${STAMP}.db"
docker compose exec -T app rm -f /tmp/backup.db
echo "Backup written to backups/carenexa-${STAMP}.db"
