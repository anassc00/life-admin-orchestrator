#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# Local development launcher — life-admin-orchestrator
#
# Starts everything needed to work locally:
#   1. Postgres + Redis via docker compose (skipped if Docker is unavailable
#      or if USE_SQLITE=true in .env)
#   2. Python deps (uv sync) + migrations
#   3. Django backend on 0.0.0.0:8001 (the port the mobile app expects)
#   4. Celery worker with embedded beat (only with --celery)
#   5. Expo frontend (pnpm + expo start)
#
# Usage:
#   scripts/dev.sh                 # backend + frontend
#   scripts/dev.sh --backend-only  # only Django (+ services)
#   scripts/dev.sh --frontend-only # only Expo
#   scripts/dev.sh --celery        # also start the Celery worker (+beat)
#
# Ctrl+C stops every process it started.
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

BACKEND=true
FRONTEND=true
CELERY=false
BACKEND_PORT="${BACKEND_PORT:-8001}"

for arg in "$@"; do
  case "$arg" in
    --backend-only) FRONTEND=false ;;
    --frontend-only) BACKEND=false ;;
    --celery) CELERY=true ;;
    *) echo "Unknown option: $arg" >&2; exit 1 ;;
  esac
done

PIDS=()
cleanup() {
  echo ""
  echo "▶ Stopping..."
  for pid in "${PIDS[@]:-}"; do
    kill "$pid" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# ── 0. Prerequisites ─────────────────────────────────────────────────────────
command -v uv >/dev/null || { echo "✗ uv not found (https://docs.astral.sh/uv/)"; exit 1; }
if $FRONTEND; then
  command -v pnpm >/dev/null || { echo "✗ pnpm not found (npm i -g pnpm)"; exit 1; }
fi

# ── 1. .env ──────────────────────────────────────────────────────────────────
if [[ ! -f .env ]]; then
  echo "▶ No .env found — creating one from .env.example (edit it afterwards)"
  cp .env.example .env
fi

if $BACKEND; then
  # ── 2. Postgres + Redis (docker compose) ──────────────────────────────────
  USE_SQLITE="$(grep -E '^USE_SQLITE=' .env | cut -d= -f2 | tr '[:upper:]' '[:lower:]' || true)"
  if [[ "$USE_SQLITE" == "true" ]]; then
    echo "▶ USE_SQLITE=true — skipping PostgreSQL and starting Redis only"
    docker compose up -d --wait redis
  elif docker info >/dev/null 2>&1; then
    echo "▶ Starting Postgres + Redis (docker compose)..."
    docker compose up -d --wait db redis
  else
    echo "⚠ Docker is not running — assuming external DATABASE_URL/REDIS_URL from .env"
  fi

  # ── 3. Python deps + migrations ────────────────────────────────────────────
  echo "▶ Installing Python dependencies (uv sync)..."
  uv sync --extra dev

  echo "▶ Applying migrations..."
  uv run python manage.py migrate --noinput

  # ── 4. Django dev server ───────────────────────────────────────────────────
  # 0.0.0.0:8001 → reachable from physical devices on the LAN
  # (frontend/constants/config.ts falls back to http://<LAN-IP>:8001)
  echo "▶ Starting Django on http://0.0.0.0:${BACKEND_PORT} ..."
  uv run python manage.py runserver "0.0.0.0:${BACKEND_PORT}" &
  PIDS+=($!)

  # ── 5. Celery (optional) ───────────────────────────────────────────────────
  if $CELERY; then
    echo "▶ Starting Celery worker (+ embedded beat)..."
    uv run celery -A config worker --beat --loglevel=info \
      --scheduler django_celery_beat.schedulers:DatabaseScheduler &
    PIDS+=($!)
  fi
fi

if $FRONTEND; then
  # ── 6. Expo frontend ─────────────────────────────────────────────────────
  echo "▶ Installing frontend dependencies (pnpm)..."
  (cd frontend && pnpm install)

  echo "▶ Starting Expo (Metro)..."
  if $BACKEND; then
    (cd frontend && pnpm start) &
    PIDS+=($!)
  else
    (cd frontend && pnpm start)
  fi
fi

if $BACKEND || { $FRONTEND && $BACKEND; }; then
  echo ""
  echo "──────────────────────────────────────────────"
  echo "  Backend : http://localhost:${BACKEND_PORT}  (health: /health/)"
  echo "  API docs: http://localhost:${BACKEND_PORT}/api/v1/docs"
  $FRONTEND && echo "  Frontend: Expo/Metro (see QR above)"
  echo "  Ctrl+C to stop everything"
  echo "──────────────────────────────────────────────"
  wait
fi
