# Developer convenience targets for the GST SaaS monorepo.
# (On Windows, run these from Git Bash / WSL, or use the underlying commands.)

.PHONY: help install dev up down backend-test backend-lint frontend-test frontend-lint test lint

help:
	@echo "Targets:"
	@echo "  install        Install backend + frontend dependencies"
	@echo "  up / down      Start / stop the Docker dev environment"
	@echo "  test           Run backend + frontend test suites"
	@echo "  lint           Run backend + frontend linters"

install:
	cd apps/backend && pip install ".[dev]"
	cd apps/frontend && npm install

up:
	docker compose up --build

down:
	docker compose down

backend-test:
	cd apps/backend && pytest

backend-lint:
	cd apps/backend && ruff check . && ruff format --check . && mypy app

frontend-test:
	cd apps/frontend && npm test

frontend-lint:
	cd apps/frontend && npm run lint && npm run format:check && npm run typecheck

test: backend-test frontend-test

lint: backend-lint frontend-lint
