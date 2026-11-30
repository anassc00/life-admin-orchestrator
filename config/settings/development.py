import dj_database_url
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
# SQLite is the default for this personal local application. Set USE_SQLITE=false
# only when deliberately testing against a local or disposable PostgreSQL service.
# An explicitly supplied DATABASE_URL still opts into that database unless the
# user explicitly sets USE_SQLITE=true.
database_url = config("DATABASE_URL", default="")
default_use_sqlite = "true" if not database_url or database_url.startswith("sqlite://") else "false"
if config("USE_SQLITE", default=default_use_sqlite, cast=bool):
    sqlite_database = (
        dj_database_url.parse(database_url, conn_max_age=0)
        if database_url.startswith("sqlite://")
        else {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",  # type: ignore[name-defined]  # noqa: F405
        }
    )
    DATABASES = {  # type: ignore[assignment]
        "default": sqlite_database,
    }
