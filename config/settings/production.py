from .base import *  # noqa: F401, F403

DEBUG = False

SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_SSL_REDIRECT = True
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
