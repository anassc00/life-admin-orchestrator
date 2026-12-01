from .base import *  # noqa: F401, F403
from .base import ALLOWED_HOSTS as BASE_ALLOWED_HOSTS

DEBUG = False

# Railway's internal healthcheck can use a Railway-provided host instead of
# the public service domain configured in ALLOWED_HOSTS.
ALLOWED_HOSTS = [*BASE_ALLOWED_HOSTS, ".railway.app"]

SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_SSL_REDIRECT = True
# Don't redirect the Railway healthcheck (plain HTTP, no X-Forwarded-Proto) to HTTPS.
SECURE_REDIRECT_EXEMPT = [r"^health/$"]
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Render (and most PaaS) terminate TLS at their proxy — without this,
# SECURE_SSL_REDIRECT causes an infinite redirect loop and health checks fail.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Whitenoise: hashed + compressed static files (Django 5.1+ uses STORAGES,
# the old STATICFILES_STORAGE setting was removed).
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
