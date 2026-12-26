#!/usr/bin/env bash
#
# Run the full local development stack for mommy-points in one command.
#
#   scripts/dev.sh
#
# Brings up Postgres + Mailpit (Docker), applies migrations, seeds a ready-to-use
# data set, then starts the Django backend and the Vite frontend. Press Ctrl-C to
# stop everything.
#
#   backend   http://127.0.0.1:8000   (Django)
#   frontend  http://localhost:5173   (Vite)
#   mailpit   http://localhost:8025   (email capture UI)
#
# Seeded logins:
#   momma@test.com / momma1234   (giver)
#   pup@test.com   / pup1234     (receiver)
#
# Run from the project root. Requires docker compose, the .venv Python, and
# node_modules installed under ui/.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

# Debug is fail-closed by default in settings (off unless explicitly enabled);
# the local dev stack turns it on for convenience.
export DJANGO_DEBUG=true

PYBIN=".venv/bin/python"
MANAGE="src/manage.py"
UI_DIR="ui"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"
MAILPIT_PORT="${MAILPIT_HTTP_PORT:-8025}"

DB_NAME="${DJANGO_DB_NAME:-mommy_points}"
DB_USER="${DJANGO_DB_USER:-mommy_points}"

PIDS=()

# Recursively terminate a process and all of its descendants, so that a command
# which forks a child (e.g. npm -> vite) does not leave an orphan behind.
kill_tree() {
  local pid="$1"
  local child
  for child in $(pgrep -P "$pid" 2>/dev/null); do
    kill_tree "$child"
  done
  kill -TERM "$pid" 2>/dev/null || true
}

cleanup() {
  trap - EXIT INT TERM
  echo ""
  echo ">> stopping dev stack"
  for pid in "${PIDS[@]}"; do
    kill_tree "$pid"
  done
  echo ">> done"
}

trap cleanup EXIT INT TERM

if [ ! -x "$PYBIN" ]; then
  echo "error: $PYBIN not found. Create the venv first (python -m venv .venv && pip install -r requirements.txt)." >&2
  exit 1
fi

if [ ! -d "$UI_DIR/node_modules" ]; then
  echo "error: $UI_DIR/node_modules not found. Run 'npm install' in $UI_DIR first." >&2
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

echo ">> applying migrations"
"$PYBIN" "$MANAGE" migrate

echo ">> seeding test data"
"$PYBIN" "$MANAGE" seed_dev

echo ">> starting backend on :$BACKEND_PORT"
"$PYBIN" "$MANAGE" runserver "0.0.0.0:$BACKEND_PORT" &
PIDS+=($!)

echo ">> starting frontend on :$FRONTEND_PORT"
( cd "$UI_DIR" && npm run dev -- --port "$FRONTEND_PORT" --host ) &
PIDS+=($!)

cat <<BANNER

  backend   http://127.0.0.1:$BACKEND_PORT
  frontend  http://localhost:$FRONTEND_PORT
  mailpit   http://localhost:$MAILPIT_PORT

  logins:
    momma@test.com / momma1234   (giver)
    pup@test.com   / pup1234     (receiver)

  press Ctrl-C to stop
BANNER

wait
