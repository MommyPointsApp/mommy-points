# Makefile for mommy-points local development.
#
# Common tasks:
#   make setup     create the venv, install deps, and migrate the database
#   make refresh   wipe all data and re-apply migrations (dev only)
#   make run       start the dev server on the host (Postgres + Mailpit in Docker)
#
# Scripts in scripts/ are also runnable directly; these targets wrap them.

PYBIN := .venv/bin/python
MANAGE := src/manage.py

.PHONY: help setup env db refresh run check shell test

help:
	@echo "Targets:"
	@echo "  setup    create venv, install deps, bring up services, migrate DB"
	@echo "  env      create venv and install dependencies only"
	@echo "  db       bring up Postgres + Mailpit and apply migrations"
	@echo "  refresh  wipe all data and re-apply migrations (dev only)"
	@echo "  run      start the Django dev server"
	@echo "  check    run Django system checks"
	@echo "  shell    open a Django shell"
	@echo "  test     run the pytest suite"

setup: env db

env:
	@if [ ! -x "$(PYBIN)" ]; then \
		python -m venv .venv; \
		$(PYBIN) -m pip install --upgrade pip; \
		$(PYBIN) -m pip install -r requirements.txt; \
	fi

db:
	./scripts/setup_db.sh

refresh:
	./scripts/refresh_db.sh

run:
	$(PYBIN) $(MANAGE) runserver

check:
	$(PYBIN) $(MANAGE) check

test:
	$(PYBIN) -m pytest

shell:
	$(PYBIN) $(MANAGE) shell
