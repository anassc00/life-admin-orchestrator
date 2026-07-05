from decouple import config

from .base import *  # noqa: F401, F403

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Allow Expo dev server (web + Metro bundler)
CORS_ALLOWED_ORIGINS = [  # type: ignore[assignment]
    "http://localhost:8081",  # Expo web / Metro
    "http://localhost:19006",  # Expo web (older)
    "http://127.0.0.1:8081",
]
CORS_ALLOW_ALL_ORIGINS = True  # Dev only — relax for any origin

# Use SQLite in development if PostgreSQL is not available.
# Set USE_SQLITE=true in .env to activate.
if config("USE_SQLITE", default="false", cast=bool):
    DATABASES = {  # type: ignore[assignment]
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",  # type: ignore[name-defined]  # noqa: F405
        }
    }
