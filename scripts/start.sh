#!/bin/bash
# Production startup — run migrations, then serve with gunicorn.
# Used as the Docker CMD (Render web service / docker-compose web).
set -e

python manage.py migrate --noinput
exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-4}" \
  --timeout 120
