# GST SaaS

Multi-tenant SaaS that prepares GSTR-1 returns for Indian e-commerce sellers
(Meesho, Amazon, Flipkart) and reconciles TCS against the GST Portal.

> **Status: Sprint 0 — project skeleton only.** No business logic, GST
> calculations, or marketplace adapters are implemented yet. This commit
> establishes a production-grade foundation: structure, runnable services,
> tests, linting, and CI.

## Documentation

The design canon lives at the repo root and in `docs/adr/`. Start with
[PROJECT_CONTEXT.md](PROJECT_CONTEXT.md), then drill into
[REQUIREMENTS.md](REQUIREMENTS.md), [ARCHITECTURE.md](ARCHITECTURE.md),
[TECH_STACK.md](TECH_STACK.md), [DATABASE_DESIGN.md](DATABASE_DESIGN.md),
[CANONICAL_DATA_MODEL.md](CANONICAL_DATA_MODEL.md), and
[TEST_STRATEGY.md](TEST_STRATEGY.md).

## Repository layout

```
.
├── apps/
│   ├── backend/        FastAPI service (Python 3.12, async SQLAlchemy, Alembic)
│   └── frontend/       React + TypeScript SPA (Vite, TanStack Query)
├── docs/adr/           Architecture Decision Records
├── docker-compose.yml  Local dev environment (db + backend + frontend)
├── Makefile            Convenience targets
└── .github/workflows/  CI (lint, types, tests, image builds)
```

## Prerequisites

- Docker + Docker Compose (simplest path), **or**
- Python 3.12 and Node 20 for running services directly.

## Quick start (Docker)

```
cp apps/backend/.env.example apps/backend/.env
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API + docs: http://localhost:8000/docs
- Liveness: http://localhost:8000/healthz · Readiness: http://localhost:8000/readyz

## Running services directly

Backend:

```
cd apps/backend
pip install ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

Frontend:

```
cd apps/frontend
npm install
npm run dev
```

## Quality gates

| Concern | Backend | Frontend |
|---|---|---|
| Lint | `ruff check .` | `npm run lint` |
| Format | `ruff format --check .` | `npm run format:check` |
| Types | `mypy app` | `npm run typecheck` |
| Tests | `pytest` | `npm test` |

Or from the repo root: `make lint` and `make test`. CI runs all of these on
every push and pull request.

## Database migrations

Alembic is scaffolded (no migrations yet). Once domain models are added:

```
cd apps/backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```
