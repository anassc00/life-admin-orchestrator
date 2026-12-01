from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from celery import shared_task

from infrastructure.di import (
    get_categorize_expense_use_case,
    get_create_invoice_use_case,
    get_execute_recurring_transactions_use_case,
    get_generate_monthly_snapshot_use_case,
)


@shared_task(name="tasks.finance.process_document", bind=True, max_retries=3)
def process_finance_document_task(self, raw_document: str) -> dict:
    """Dispatch a raw financial document to the FinanceAgent for extraction and persistence."""
    from application.agents.finance_agent import FinanceAgentOrchestrator

    agent = FinanceAgentOrchestrator(
        create_invoice_uc=get_create_invoice_use_case(),
        categorize_expense_uc=get_categorize_expense_use_case(),
    )
    result = agent.run(raw_document)
    return {"error": result.get("error")}


@shared_task(name="tasks.finance.generate_recurring_transactions")
def generate_recurring_transactions_task() -> dict:
    """F10 — Daily task: generate transactions for all due recurring definitions."""
    from application.clock import local_date

    uc = get_execute_recurring_transactions_use_case()
    created, skipped = uc.execute(local_date())
    return {"created": created, "skipped": skipped}


@shared_task(name="tasks.finance.fetch_market_rates", bind=True, max_retries=2)
def fetch_market_rates_task(self) -> dict:
    """Fetch BCV and Binance reference rates without invalidating prior data.

    The task is scheduled at 09:00, 14:00, and 21:00 in America/Caracas.
    Each source is independent: a failed request is reported while the latest
    successful persisted value remains available to the application.
    """
    from domain.entities.finance import MarketRate, RateSource
    from infrastructure.repositories.finance import DjangoMarketRateRepository

    repo = DjangoMarketRateRepository()
    now = datetime.now(tz=UTC)
    fetched: list[str] = []
    errors: list[str] = []

    sources = (
        ("BCV USD/VES", lambda: _dolarapi_rate("dolares/oficial"), RateSource.BCV, "USD/VES"),
        ("BCV EUR/VES", lambda: _dolarapi_rate("euros/oficial"), RateSource.BCV, "EUR/VES"),
        (
            "Binance USDT/VES BUY",
            lambda: _binance_p2p_rate("BUY"),
            RateSource.BINANCE,
            "USDT/VES/BUY",
        ),
        (
            "Binance USDT/VES SELL",
            lambda: _binance_p2p_rate("SELL"),
            RateSource.BINANCE,
            "USDT/VES/SELL",
        ),
    )
    for label, fetcher, source, pair in sources:
        try:
            rate = fetcher()
            repo.save(MarketRate(source=source, currency_pair=pair, rate=rate, fetched_at=now))
            fetched.append(pair)
        except Exception as exc:
            errors.append(f"{label} fetch failed: {exc}")
            repo.save(
                MarketRate(
                    source=source,
                    currency_pair=pair,
                    rate=None,
                    fetched_at=now,
                    status="error",
                    error=str(exc),
                )
            )

    # Cleanup records older than 30 days
    cutoff = now - timedelta(days=30)
    deleted = repo.delete_older_than(cutoff)

    if not fetched and errors:
        raise self.retry(exc=RuntimeError("All market-rate sources failed"), countdown=60)
    notified = _notify_users_rates_updated(fetched)
    return {"fetched": fetched, "errors": errors, "cleaned_up": deleted, "notified": notified}


def _notify_users_rates_updated(fetched: list[str]) -> int:
    """Create one in-app and push notification after a successful rate refresh."""
    if not fetched:
        return 0

    from domain.entities.notifications import NotificationType
    from infrastructure.di import get_create_notification_use_case
    from infrastructure.django_app.models.finance import AccountModel
    from infrastructure.notifications.push import send_push_notification

    labels = {
        "USD/VES": "BCV dólar",
        "EUR/VES": "BCV euro",
        "USDT/VES/BUY": "Binance compra",
        "USDT/VES/SELL": "Binance venta",
    }
    updated = ", ".join(labels.get(pair, pair) for pair in fetched)
    title = "Tasas actualizadas"
    body = f"Se actualizaron: {updated}."
    create_uc = get_create_notification_use_case()
    user_ids = list(AccountModel.objects.values_list("user_id", flat=True).distinct())
    for user_id in user_ids:
        create_uc.execute(
            user_id=user_id,
            type=NotificationType.RATES_UPDATED,
            title=title,
            body=body,
        )
        send_push_notification(
            user_id,
            title=title,
            body=body,
            data={"type": NotificationType.RATES_UPDATED.value, "rates": fetched},
        )
    return len(user_ids)


def _fetch_json(url: str, params: dict[str, str] | None = None) -> Any:
    if params:
        url = f"{url}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "life-admin-orchestrator/1.0"})
    with urlopen(request, timeout=10) as response:  # noqa: S310 - fixed HTTPS endpoints
        import json

        return json.loads(response.read().decode("utf-8"))


def _dolarapi_rate(path: str) -> Decimal:
    data = _fetch_json(f"https://ve.dolarapi.com/v1/{path}")
    value = data.get("promedio") or data.get("venta") or data.get("precio")
    if value is None or Decimal(str(value)) <= 0:
        raise ValueError("DolarAPI response did not contain a positive rate")
    return Decimal(str(value))


def _binance_p2p_rate(trade_type: str) -> Decimal:
    try:
        data = _fetch_json(
            "https://www.binance.com/bapi/c2c/v1/public/c2c/agent/quote-price",
            {"fiat": "VES", "asset": "USDT", "tradeType": trade_type},
        )
        value = _find_numeric(data, ("price", "referencePrice"))
    except Exception:
        # Public P2P search is a fallback when the quote endpoint is unavailable.
        data = _post_json(
            "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search",
            {
                "asset": "USDT",
                "fiat": "VES",
                "tradeType": trade_type,
                "page": 1,
                "rows": 10,
                "payTypes": [],
                "publisherType": None,
                "merchantCheck": False,
            },
        )
        value = _find_numeric(data, ("price",))
    if value is None or value <= 0:
        raise ValueError("Binance response did not contain a positive quote")
    return value


def _post_json(url: str, payload: dict[str, Any]) -> Any:
    import json

    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"User-Agent": "life-admin-orchestrator/1.0", "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=10) as response:  # noqa: S310 - fixed HTTPS endpoint
        return json.loads(response.read().decode("utf-8"))


def _find_numeric(value: Any, keys: tuple[str, ...]) -> Decimal | None:
    if isinstance(value, dict):
        for key in keys:
            if key in value and value[key] is not None:
                try:
                    return Decimal(str(value[key]))
                except Exception:
                    pass
        for child in value.values():
            found = _find_numeric(child, keys)
            if found is not None:
                return found
    elif isinstance(value, list):
        for child in value:
            found = _find_numeric(child, keys)
            if found is not None:
                return found
    return None


@shared_task(name="tasks.finance.generate_monthly_snapshot")
def generate_monthly_snapshot_task() -> dict:
    """DB7 — Month-end task: materialise previous month's financials for all users.

    Intended to run on the 1st of each month (e.g. cron: 0 2 1 * *) so that
    balance_cache reflects the true end-of-month state.
    Configure via Django admin › Periodic Tasks (django-celery-beat).
    """
    from application.clock import local_date
    from infrastructure.django_app.models.finance import AccountModel

    # Determine previous month
    today = local_date().replace(day=1)
    if today.month == 1:
        year, month = today.year - 1, 12
    else:
        year, month = today.year, today.month - 1

    uc = get_generate_monthly_snapshot_use_case()
    user_ids = list(AccountModel.objects.values_list("user_id", flat=True).distinct())
    for user_id in user_ids:
        uc.execute(user_id=user_id, year=year, month=month)

    return {"snapshots": len(user_ids), "year": year, "month": month}
