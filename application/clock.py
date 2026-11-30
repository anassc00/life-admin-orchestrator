"""Application calendar clock for user-facing finance periods."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

CARACAS_TZ = ZoneInfo("America/Caracas")


def local_date() -> date:
    """Return today's calendar date in the product's configured finance zone."""
    return datetime.now(CARACAS_TZ).date()
