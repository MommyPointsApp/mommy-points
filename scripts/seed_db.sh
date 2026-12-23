#!/usr/bin/env bash
#
# Seed the development database for mommy-points with a ready-to-use data set.
#
#   scripts/seed_db.sh
#
# Brings up Postgres + Mailpit (if not already running), waits for Postgres to
# accept connections, ensures the schema is up to date, then runs the
# seed_dev management command, which wipes all application data and creates one
# family with a verified giver and receiver:
#
#   Test Family
#     giver    momma@test.com / momma1234
#     receiver pup@test.com   / pup1234
#
# Intended for local development only. Run from the project root. Requires
# docker compose and the .venv Python.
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

echo ">> ensuring schema is up to date"
"$PYBIN" "$MANAGE" migrate

echo ">> seeding test data"
"$PYBIN" "$MANAGE" seed_dev

echo ">> database seeded"
