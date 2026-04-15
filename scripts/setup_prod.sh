#!/usr/bin/env bash
# =============================================================================
# Massar+ Backend — Production Initialization Script
# Run this once on a fresh server after cloning.
# Tested on Ubuntu 22.04 / Debian 12.
# Usage: sudo bash scripts/setup_prod.sh
# =============================================================================

set -e

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   Massar+ Backend — Production Setup     ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── 1. System packages ───────────────────────────────────────────────────────
echo "▶ Installing system packages..."
apt-get update -q
apt-get install -y -q \
    curl git python3 python3-pip \
    redis-server postgresql postgresql-contrib \
    nginx certbot python3-certbot-nginx \
    supervisor

echo "  ✓ System packages installed"

# ── 2. Install uv ────────────────────────────────────────────────────────────
echo ""
echo "▶ Installing uv..."
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.cargo/bin:$PATH"
echo "  ✓ uv installed"

# ── 3. Python dependencies ───────────────────────────────────────────────────
echo ""
echo "▶ Installing Python dependencies..."
uv sync --no-dev
echo "  ✓ Dependencies installed"

# ── 4. Environment file ──────────────────────────────────────────────────────
echo ""
echo "▶ Setting up .env..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "  ⚠  IMPORTANT: Edit .env now and set all required variables!"
    echo "  Required: SECRET_KEY, DATABASE_URL (Postgres), GEMINI_API_KEY, ORS_API_KEY"
    read -p "  Press Enter after editing .env to continue..." _
fi

# ── 5. PostgreSQL setup ──────────────────────────────────────────────────────
echo ""
echo "▶ Setting up PostgreSQL..."
DB_NAME="massar_db"
DB_USER="massar_user"
DB_PASS=$(python3 -c "import secrets; print(secrets.token_hex(16))")

sudo -u postgres psql -c "CREATE USER $DB_USER WITH PASSWORD '$DB_PASS';" 2>/dev/null || echo "  User already exists"
sudo -u postgres psql -c "CREATE DATABASE $DB_NAME OWNER $DB_USER;" 2>/dev/null || echo "  DB already exists"
echo "  ✓ PostgreSQL: $DB_NAME (user: $DB_USER)"
echo "  Update .env: DATABASE_URL=postgresql+asyncpg://$DB_USER:$DB_PASS@localhost:5432/$DB_NAME"

# ── 6. Redis ─────────────────────────────────────────────────────────────────
echo ""
echo "▶ Starting Redis..."
systemctl enable redis-server
systemctl start redis-server
echo "  ✓ Redis running on localhost:6379"

# ── 7. Run DB migrations ─────────────────────────────────────────────────────
echo ""
echo "▶ Running database migrations..."
uv run alembic upgrade head
echo "  ✓ Migrations complete"

# ── 8. Supervisor config (app + celery worker) ───────────────────────────────
echo ""
echo "▶ Configuring Supervisor..."
APP_DIR=$(pwd)
cat > /etc/supervisor/conf.d/massar.conf << SUPERVISOR
[program:massar-api]
command=$APP_DIR/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
directory=$APP_DIR
autostart=true
autorestart=true
stderr_logfile=/var/log/massar-api.err.log
stdout_logfile=/var/log/massar-api.out.log
user=www-data
environment=PATH="$APP_DIR/.venv/bin"

[program:massar-worker]
command=$APP_DIR/.venv/bin/celery -A app.workers.celery_app worker --loglevel=info -Q massar
directory=$APP_DIR
autostart=true
autorestart=true
stderr_logfile=/var/log/massar-worker.err.log
stdout_logfile=/var/log/massar-worker.out.log
user=www-data
environment=PATH="$APP_DIR/.venv/bin"
SUPERVISOR

supervisorctl reread
supervisorctl update
echo "  ✓ Supervisor configured"

# ── 9. Nginx reverse proxy ────────────────────────────────────────────────────
echo ""
read -p "▶ Enter your domain name (e.g. api.massar.dz): " DOMAIN
cat > /etc/nginx/sites-available/massar << NGINX
server {
    listen 80;
    server_name $DOMAIN;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
    }
}
NGINX

ln -sf /etc/nginx/sites-available/massar /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
echo "  ✓ Nginx configured for $DOMAIN"

# ── 10. SSL certificate ──────────────────────────────────────────────────────
echo ""
read -p "▶ Set up SSL with Let's Encrypt? (y/n): " DO_SSL
if [ "$DO_SSL" = "y" ]; then
    read -p "  Enter your email for Let's Encrypt: " SSL_EMAIL
    certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m "$SSL_EMAIL"
    echo "  ✓ SSL certificate installed"
fi

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║          Production Setup Done!          ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "  API running at: https://$DOMAIN"
echo "  View logs:      tail -f /var/log/massar-api.out.log"
echo "  Restart all:    supervisorctl restart all"
echo ""
