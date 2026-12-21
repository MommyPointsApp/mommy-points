#!/usr/bin/env bash
#
# Create and migrate the development database for mommy-points.
#
#   scripts/setup_db.sh
#
# Brings up Postgres + Mailpit (if not already running), waits for Postgres to
# accept connections, then runs migrations. Safe to re-run: an existing schema
# is migrated forward rather than recreated. Use scripts/refresh_db.py to wipe
# data.
#
# Run from the project root. Requires docker compose and the .venv Python.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYBIN=".venv/bin/python"
MANAGE="src/manage.py"

if [ ! -x "$PYBIN" ]; then
  echo "error: $PYBIN not found. Create the venv first (python -m venv .venv && pip install -r requirements.txt)." >&2
  exit 1
fi

echo ">> bringing up Postgres + Mailpit"
docker compose up -d

echo ">> waiting for Postgres to accept connections"
for _ in $(seq 1 30); do
  if docker compose exec -T db pg_isready -U "${DJANGO_DB_USER:-mommy_points}" -d "${DJANGO_DB_NAME:-mommy_points}" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

echo ">> applying migrations"
"$PYBIN" "$MANAGE" migrate

echo ">> database ready"
