# Deployment Guide — Render.com + Mobile

## Overview

This guide covers deploying the full stack to [Render.com](https://render.com):

- **Django backend** → Render Web Service (gunicorn)
- **Celery worker** → Render Background Worker
- **Celery beat** → Render Background Worker
- **PostgreSQL** → Render Managed Postgres
- **Redis** → Render Managed Redis
- **Mobile app** → EAS build pointing to the Render URL

---

## 0. Repo Audit — Actual State vs This Guide (2026-07-05)

Verified against the working tree (branch `main`, uncommitted Sprint 8 changes included).

> **UPDATE (same day): all items below were FIXED.** Applied: whitenoise (`STORAGES`, since
> `STATICFILES_STORAGE` was removed in Django 5.1+ — the snippet in §1 is outdated), `/health/`
> endpoint, `render.yaml`, `Dockerfile` rebuilt (uv `--frozen`, `collectstatic` without `|| true`,
> `CMD scripts/start.sh`), `.dockerignore` (excludes `.env`), env-driven CORS,
> `SECURE_PROXY_SSL_HEADER`, `eas.json` preview/production env + `frontend/.env.production`,
> 0-byte dump deleted, and `scripts/dev.sh` for local development. Sections below are kept as
> the audit record.

### ✅ Already done (guide steps redundant or partial)

| Item | Where | Note |
|---|---|---|
| `gunicorn` dependency | `pyproject.toml:21` | Already present — no need to add |
| `STATIC_URL` / `STATIC_ROOT` | `config/settings/base.py:102-103` | Already set — step 1 only needs the whitenoise dep + middleware + storage |
| `ALLOWED_HOSTS` env-driven | `config/settings/base.py:10-14` | Already reads `ALLOWED_HOSTS` env var — the step 5 change is **unnecessary** |
| `DATABASE_URL` parsing | `config/settings/base.py:66-77` | Already handles `sslmode`/`channel_binding` (Neon-ready) |
| `django-celery-beat` | `pyproject.toml` + `base.py:25,117` | Added (uncommitted); `CELERY_BEAT_SCHEDULER` already configured |
| SSL/HSTS hardening | `config/settings/production.py` | `SECURE_SSL_REDIRECT`, HSTS, secure cookies already set |

### ❌ Missing (still required)

- **whitenoise**: not installed anywhere — with `DEBUG=False`, `/static/` (admin + web templates) will 404 in production.
- **Health endpoint**: no `adapters/api/health.py`, no `/health/` route in `config/urls.py`.
- **`render.yaml`**: does not exist.
- **Dockerfile has NO `CMD` at all** — the guide says "replace the CMD", but there is nothing to replace; the image currently builds but starts nothing. `scripts/start.sh` doesn't exist either (no `scripts/` dir).
- **CORS**: `CORS_ALLOWED_ORIGINS` is hardcoded to `[]` in `base.py:42` — the step 5 CORS change is still needed (relevant for Expo web; native apps don't send CORS).

### 🔴 Critical discoveries NOT covered by this guide

1. **Redirect loop behind Render's proxy**: `production.py` sets `SECURE_SSL_REDIRECT = True` but is missing
   `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`. Render terminates TLS at its proxy, so every request reaches Django as plain HTTP → infinite 301 loop and **failed health checks**. Must add before first deploy.
2. **Secrets baked into the Docker image**: there is **no `.dockerignore`** and the Dockerfile does `COPY . .` — the real `.env` (SECRET_KEY, DATABASE_URL, REDIS_URL) gets copied into every image, along with `.git`, `.venv`, `frontend/node_modules`, and caches. Security issue + slow builds. The `.dockerignore` in section 10 is **not optional** — it must include `.env`.
3. **Production mobile build would point at a LAN IP**: `eas.json` only sets `EXPO_PUBLIC_API_URL` on the **development** profile (`http://192.168.0.199:8001`, uncommitted). The `production` profile has no `env`, so a production build falls back to `DEV_FALLBACK = http://192.168.0.199:8001` (`frontend/constants/config.ts:8`). Step 6 is still fully pending.
4. **`collectstatic || true` masks failures** (`Dockerfile:20`): with `CompressedManifestStaticFilesStorage`, a silently failed collectstatic becomes a runtime 500 on every page. Remove `|| true` once whitenoise is configured.
5. **Non-reproducible image builds**: `uv.lock` exists but the Dockerfile installs with `pip install -e .` from `pyproject.toml` only — versions can drift between local and production. Prefer `uv sync --frozen` in the image.
6. **Leftover file**: `backup_neon_20260606_231249.dump` at the repo root is **0 bytes** — dead file, safe to delete (and otherwise gets copied into the image).

### ⚠️ Guide corrections — Render facts (verified 2026-07-05)

- **Background workers have NO free plan** (they start at ~$7/mo). The `plan: free` on the worker and beat services in section 3 is invalid. Options:
  - Pay for 2 workers (~$14/mo), or
  - **Fold beat into the worker** — one paid service: `celery -A config worker --beat --loglevel=info` (fine with a single worker), or
  - Use Render cron jobs for the scheduled tasks.
- **`type: redis` is a deprecated alias** — use `type: keyvalue`. New instances run **Valkey** (drop-in Redis replacement; Celery works unchanged).
- **Free Postgres expires after 30 days, not 90** (policy changed May 2024), with a 14-day grace period to upgrade before deletion.

---

## 1. Fix Static Files (required before deploy)

The project currently has no static file serving strategy for production. Add `whitenoise` — the simplest solution that requires no external storage.

**pyproject.toml** — add to dependencies:
```
whitenoise[brotli] >= 6.7
```

**config/settings/base.py** — add to `MIDDLEWARE` (right after `SecurityMiddleware`):
```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # ← add here
    ...
]

# Static files
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"
```

---

## 2. Add a Health Check Endpoint

Render uses HTTP health checks to determine if the service is healthy. Add a lightweight endpoint.

**adapters/api/health.py**:
```python
from django.http import JsonResponse

def health(request):
    return JsonResponse({"status": "ok"})
```

**config/urls.py** — register it:
```python
from adapters.api.health import health

urlpatterns = [
    path("health/", health),
    ...
]
```

---

## 3. Create `render.yaml` (Infrastructure as Code)

Create this file at the project root. Render reads it to provision all services automatically.

```yaml
# render.yaml
databases:
  - name: life-admin-db
    databaseName: life_admin
    user: life_admin
    plan: free

services:
  # ── Key Value (Valkey — Redis-compatible) ─────────────────────────────────
  - type: keyvalue  # "redis" is a deprecated alias
    name: life-admin-redis
    plan: free
    ipAllowList: []

  # ── Django Web ─────────────────────────────────────────────────────────────
  - type: web
    name: life-admin-web
    plan: free
    runtime: docker
    dockerfilePath: ./Dockerfile
    healthCheckPath: /health/
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: life-admin-db
          property: connectionString
      - key: REDIS_URL
        fromService:
          name: life-admin-redis
          type: keyvalue
          property: connectionString
      - key: DJANGO_SETTINGS_MODULE
        value: config.settings.production
      - key: SECRET_KEY
        generateValue: true
      - key: ALLOWED_HOSTS
        value: life-admin-web.onrender.com
      - key: DEBUG
        value: "False"
      - key: ANTHROPIC_API_KEY
        sync: false  # set manually in Render dashboard

  # ── Celery Worker (+ embedded beat) ────────────────────────────────────────
  # NOTE: background workers have NO free plan (start ~$7/mo).
  # --beat embeds the scheduler in the worker → one paid service instead of two.
  - type: worker
    name: life-admin-worker
    plan: starter
    runtime: docker
    dockerfilePath: ./Dockerfile
    dockerCommand: celery -A config worker --beat --loglevel=info --concurrency=2 --scheduler django_celery_beat.schedulers:DatabaseScheduler
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: life-admin-db
          property: connectionString
      - key: REDIS_URL
        fromService:
          name: life-admin-redis
          type: keyvalue
          property: connectionString
      - key: DJANGO_SETTINGS_MODULE
        value: config.settings.production
      - key: SECRET_KEY
        fromService:
          name: life-admin-web
          type: web
          property: SECRET_KEY
      - key: ANTHROPIC_API_KEY
        sync: false

  # ── Celery Beat ────────────────────────────────────────────────────────────
  # Removed as a separate service: beat runs embedded in life-admin-worker
  # (--beat flag above). Split it back out only if you scale to >1 worker
  # (embedded beat on multiple workers would duplicate scheduled tasks).
```

---

## 4. Update `Dockerfile` — Run Migrations at Startup

The current Dockerfile runs `collectstatic` at build time (correct). Migrations should run at startup, not build time, because the database is not available during the build.

Add a startup script:

**scripts/start.sh**:
```bash
#!/bin/bash
set -e
python manage.py migrate --noinput
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4 --timeout 120
```

**Dockerfile** — replace the CMD:
```dockerfile
COPY scripts/start.sh /start.sh
RUN chmod +x /start.sh
CMD ["/start.sh"]
```

---

## 5. Update CORS + Proxy SSL Header (`ALLOWED_HOSTS` already done)

> ✅ `ALLOWED_HOSTS` is already env-driven in `config/settings/base.py:10-14` — no change needed.
> ❌ CORS is still hardcoded to `[]` in `base.py:42`.
> 🔴 `SECURE_PROXY_SSL_HEADER` is missing — required to avoid a redirect loop behind Render's proxy (see audit §0).

**config/settings/base.py** — make CORS dynamic:
```python
CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS",
    default="",
    cast=lambda v: [o.strip() for o in v.split(",") if o.strip()],
)
```

**config/settings/production.py** — trust Render's proxy header:
```python
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
```

In Render dashboard (or `render.yaml`), set:
```
ALLOWED_HOSTS=life-admin-web.onrender.com
CORS_ALLOWED_ORIGINS=https://life-admin-web.onrender.com
```

---

## 6. Configure the Mobile App for Production

The mobile app reads `EXPO_PUBLIC_API_URL` to point to the backend.

**frontend/.env.production**:
```env
EXPO_PUBLIC_API_URL=https://life-admin-web.onrender.com
```

**frontend/eas.json** — add env to the production profile:
```json
{
  "build": {
    "production": {
      "env": {
        "EXPO_PUBLIC_API_URL": "https://life-admin-web.onrender.com"
      }
    }
  }
}
```

Then build with EAS:
```bash
cd frontend
eas build --profile production --platform android
eas build --profile production --platform ios
```

---

## 7. Step-by-Step First Deploy

```bash
# 1. Install whitenoise
uv add "whitenoise[brotli]>=6.7"

# 2. Create the files listed above
#    - IMPROVEMENTS.md (this file) ✓
#    - render.yaml
#    - scripts/start.sh
#    - adapters/api/health.py

# 3. Collect statics locally to verify whitenoise works
python manage.py collectstatic --noinput

# 4. Push to your Git remote (GitHub/GitLab)
git add render.yaml scripts/start.sh ...
git commit -m "feat(deploy): add Render.com deployment config"
git push origin main

# 5. In Render dashboard → New → Blueprint → connect repo → render.yaml
#    Render will provision: PostgreSQL, Redis, Web, Worker, Beat

# 6. After first deploy, set ANTHROPIC_API_KEY in the Render dashboard
#    (marked sync: false in render.yaml)

# 7. Create Django superuser (one-off shell)
#    Render dashboard → Web Service → Shell tab:
python manage.py createsuperuser

# 8. In Django admin, configure Celery Beat periodic tasks
#    /admin/ → Periodic Tasks
```

---

## 8. Environment Variables Reference

| Variable | Where | Example |
|---|---|---|
| `SECRET_KEY` | Auto-generated by Render | — |
| `DEBUG` | Web/Worker/Beat | `False` |
| `ALLOWED_HOSTS` | Web | `life-admin-web.onrender.com` |
| `DATABASE_URL` | Web/Worker/Beat | auto from Postgres |
| `REDIS_URL` | Web/Worker/Beat | auto from Redis |
| `ANTHROPIC_API_KEY` | Web/Worker | `sk-ant-...` (set manually) |
| `CORS_ALLOWED_ORIGINS` | Web | `https://life-admin-web.onrender.com` |
| `DJANGO_SETTINGS_MODULE` | all | `config.settings.production` |

---

## 9. Free Tier Caveats

- **Render free services spin down after 15 min of inactivity.** The first request after spin-down takes ~30s. For the mobile app this means the first API call may be slow after idle periods.
- **Free Postgres is limited to 1 GB** and **expires after 30 days** (policy changed May 2024 — previously 90), with a 14-day grace period to upgrade before Render deletes the data. For anything beyond a throwaway test, plan on the paid Starter tier from day one.
- **Background workers are NOT free** — Celery worker/beat require a paid plan (~$7/mo per service). The `render.yaml` above embeds beat in the worker to keep it to one paid service.
- **Free Key Value (Valkey) has no persistence** — Celery Beat schedules survive in Postgres (via `django_celery_beat`), but Celery task results stored in the key-value store will be lost on restart. This is acceptable for this project. (New Render instances run Valkey, a drop-in Redis replacement — Celery works unchanged.)
- **Static files**: whitenoise serves them from memory; no extra disk needed.

---

## 10. Optional Improvements

- [ ] Add **Sentry** for error tracking: `sentry-sdk[django]`
- [ ] Add **`django-health-check`** for detailed health endpoint (DB, Redis, Celery)
- [ ] Configure **`SECURE_SSL_REDIRECT = True`** in production settings (already done)
- [x] ~~Optional~~ **REQUIRED** — add a **`.dockerignore`** (see audit §0: without it, `COPY . .` bakes the real `.env` with secrets into every image):
  ```
  .git
  .venv
  .env
  .pytest_cache
  .ruff_cache
  .mypy_cache
  __pycache__
  *.sqlite3
  *.dump
  frontend/node_modules
  frontend/.expo
  tests/
  ```
- [ ] Use **Render's managed cron jobs** as an alternative to Celery Beat for simple scheduled tasks
- [ ] Add **HTTPS redirect enforcement** at the Django level (already configured in `production.py`)
