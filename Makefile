# Makefile for mommy-points local development.
#
# Common tasks:
#   make setup     create the venv, install deps, and migrate the database
#   make refresh   wipe all data and re-apply migrations (dev only)
#   make dev       start backend + frontend together (migrate + seed + run)
#
# Scripts in scripts/ are also runnable directly; these targets wrap them.

PYBIN := .venv/bin/python
MANAGE := src/manage.py

.PHONY: help setup env db seed clean refresh run dev check shell test

help:
	@echo "Targets:"
	@echo "  setup    create venv, install deps, bring up services, migrate DB"
	@echo "  env      create venv and install dependencies only"
	@echo "  db       bring up Postgres + Mailpit and apply migrations"
	@echo "  seed     bring up services, migrate, and seed test data (dev only)"
	@echo "  clean    wipe all data and re-apply migrations (dev only)"
	@echo "  refresh  wipe all data and re-apply migrations (dev only)"
	@echo "  run      start the Django dev server"
	@echo "  dev      start backend + frontend together (migrate + seed + run)"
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

seed:
	./scripts/seed_db.sh

clean refresh:
	./scripts/refresh_db.sh

run:
	$(PYBIN) $(MANAGE) runserver

dev:
	./scripts/dev.sh

check:
	$(PYBIN) $(MANAGE) check

test:
	$(PYBIN) -m pytest

shell:
	$(PYBIN) $(MANAGE) shell
