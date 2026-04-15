#!/usr/bin/env bash
# =============================================================================
# Massar+ Backend — Utility Commands Reference
# These are NOT meant to be run sequentially — pick what you need.
# =============================================================================

# ── Local Development ─────────────────────────────────────────────────────────

# Start dev server with hot reload
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start Celery worker (requires Redis running)
uv run celery -A app.workers.celery_app worker --loglevel=info -Q massar

# Start Celery beat scheduler (for periodic tasks, if needed)
uv run celery -A app.workers.celery_app beat --loglevel=info

# ── Database ──────────────────────────────────────────────────────────────────

# Create a new migration (after changing models)
uv run alembic revision --autogenerate -m "describe your change"

# Apply all migrations
uv run alembic upgrade head

# Rollback one migration
uv run alembic downgrade -1

# Show current migration
uv run alembic current

# ── Docker (Production) ───────────────────────────────────────────────────────

# Start all services (dev mode, no nginx)
docker compose up -d

# Start with nginx (production)
docker compose --profile production up -d

# View logs
docker compose logs -f api
docker compose logs -f worker

# Rebuild after code changes
docker compose build api worker && docker compose up -d api worker

# Run migrations inside Docker
docker compose exec api alembic upgrade head

# Stop everything
docker compose down

# Stop and remove volumes (WARNING: deletes all data)
docker compose down -v

# ── Dependencies ──────────────────────────────────────────────────────────────

# Add a new package
uv add package-name

# Remove a package
uv remove package-name

# Update all packages
uv sync --upgrade

# ── Testing ───────────────────────────────────────────────────────────────────

# Run tests
uv run pytest

# Run tests with coverage
uv run pytest --cov=app --cov-report=html

# ── Git ───────────────────────────────────────────────────────────────────────

# Quick status and log
git status
git log --oneline -10
