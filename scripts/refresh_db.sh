#!/usr/bin/env bash
#
# Refresh the development database for mommy-points: drop all tables and
# re-apply migrations, leaving a clean, up-to-date schema with no data.
#
#   scripts/refresh_db.sh
#
# Destroys all data in the dev database. Intended for local development only.
# Run from the project root. Requires docker compose and the .venv Python.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYBIN=".venv/bin/python"
MANAGE="src/manage.py"

DB_NAME="${DJANGO_DB_NAME:-mommy_points}"
DB_USER="${DJANGO_DB_USER:-mommy_points}"

if [ ! -x "$PYBIN" ]; then
  echo "error: $PYBIN not found. Create the venv first (python -m venv .venv && pip install -r requirements.txt)." >&2
  exit 1
fi

echo ">> bringing up Postgres + Mailpit"
docker compose up -d

echo ">> waiting for Postgres to accept connections"
for _ in $(seq 1 30); do
  if docker compose exec -T db pg_isready -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

echo ">> dropping and recreating schema public (this erases all data)"
docker compose exec -T db psql -U "$DB_USER" -d "$DB_NAME" \
  -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"

echo ">> re-applying migrations"
"$PYBIN" "$MANAGE" migrate

echo ">> database refreshed"
