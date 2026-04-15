#!/usr/bin/env bash
# =============================================================================
# Massar+ Backend — Local Development Setup Script
# Run this once after cloning the repo.
# Usage: bash scripts/setup_dev.sh
# =============================================================================

set -e  # Exit on any error

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║     Massar+ Backend — Dev Setup          ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── 1. Check prerequisites ──────────────────────────────────────────────────
echo "▶ Checking prerequisites..."

command -v uv >/dev/null 2>&1 || {
    echo "  ✗ uv not found. Installing..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
}
echo "  ✓ uv: $(uv --version)"

command -v git >/dev/null 2>&1 || { echo "  ✗ git is required. Install it first."; exit 1; }
echo "  ✓ git: $(git --version)"

# ── 2. Create virtual environment & install dependencies ────────────────────
echo ""
echo "▶ Installing Python dependencies..."
uv sync
echo "  ✓ Dependencies installed"

# ── 3. Set up .env ──────────────────────────────────────────────────────────
echo ""
echo "▶ Setting up environment file..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "  ✓ .env created from .env.example"
    echo "  ⚠  Edit .env and add your API keys before running the server."
else
    echo "  ✓ .env already exists — skipping"
fi

# ── 4. Run database migrations ──────────────────────────────────────────────
echo ""
echo "▶ Setting up database..."
# For local SQLite dev, the app creates tables automatically on startup.
# For production Postgres, run: uv run alembic upgrade head
echo "  ✓ SQLite DB will be auto-created on first server start"

# ── 5. Seed static data ─────────────────────────────────────────────────────
echo ""
echo "▶ Verifying seed data..."
if [ -f data/wilayas.json ] && [ -f data/communes.json ] && [ -f data/universities.json ]; then
    WILAYA_COUNT=$(python3 -c "import json; print(len(json.load(open('data/wilayas.json'))))")
    COMMUNE_COUNT=$(python3 -c "import json; d=json.load(open('data/communes.json')); print(sum(len(v) for v in d.values()))")
    UNI_COUNT=$(python3 -c "import json; print(len(json.load(open('data/universities.json'))))")
    echo "  ✓ $WILAYA_COUNT wilayas | $COMMUNE_COUNT communes | $UNI_COUNT universities"
else
    echo "  ✗ Seed data missing! Check data/ directory."
    exit 1
fi

# ── 6. Verify app imports ────────────────────────────────────────────────────
echo ""
echo "▶ Verifying app imports..."
uv run python -c "from app.main import app; print('  ✓', len([r for r in app.routes]), 'routes registered')"

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║              Setup Complete!             ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "  Start dev server:   uv run uvicorn app.main:app --reload"
echo "  API docs:           http://localhost:8000/docs"
echo "  Health check:       http://localhost:8000/health"
echo ""
echo "  Required before AI works:"
echo "    → Set GEMINI_API_KEY in .env"
echo "    → Set ORS_API_KEY in .env (for travel times)"
echo ""
