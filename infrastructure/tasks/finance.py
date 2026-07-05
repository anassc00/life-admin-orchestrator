from datetime import UTC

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
    from datetime import date

    uc = get_execute_recurring_transactions_use_case()
    created, skipped = uc.execute(date.today())
    return {"created": created, "skipped": skipped}


@shared_task(name="tasks.finance.fetch_market_rates", bind=True, max_retries=2)
def fetch_market_rates_task(self) -> dict:
    """BL3 — Fetch BCV exchange rates 3x/day and persist to DB.

    Fetches USD/VES from ve.dolarapi.com/v1/dolares/oficial (BCV official rate).
    Configure via Django admin › Periodic Tasks: cron 0 8,14,20 * * *.
    Old records > 30 days are cleaned up on each run.
    """
    from datetime import datetime, timedelta
    from decimal import Decimal

    import requests

    from domain.entities.finance import MarketRate, RateSource
    from infrastructure.repositories.finance import DjangoMarketRateRepository

    repo = DjangoMarketRateRepository()
    now = datetime.now(tz=UTC)
    fetched: list[str] = []
    errors: list[str] = []

    try:
        response = requests.get("https://ve.dolarapi.com/v1/dolares/oficial", timeout=10)
        response.raise_for_status()
        data = response.json()
        # API returns: {"promedio": "...", "compra": "...", "venta": "...", "fuente": "BCV", ...}
        rate_value = data.get("promedio") or data.get("venta")
        if rate_value:
            repo.save(
                MarketRate(
                    source=RateSource.BCV,
                    currency_pair="USD/VES",
                    rate=Decimal(str(rate_value)),
                    fetched_at=now,
                )
            )
            fetched.append("USD/VES")
    except Exception as exc:
        errors.append(f"BCV fetch failed: {exc}")
        raise self.retry(exc=exc, countdown=60)

    # Cleanup records older than 30 days
    cutoff = now - timedelta(days=30)
    deleted = repo.delete_older_than(cutoff)

    return {"fetched": fetched, "errors": errors, "cleaned_up": deleted}


@shared_task(name="tasks.finance.generate_monthly_snapshot")
def generate_monthly_snapshot_task() -> dict:
    """DB7 — Month-end task: materialise previous month's financials for all users.

    Intended to run on the 1st of each month (e.g. cron: 0 2 1 * *) so that
    balance_cache reflects the true end-of-month state.
    Configure via Django admin › Periodic Tasks (django-celery-beat).
    """
    from datetime import date

    from infrastructure.django_app.models.finance import AccountModel

    # Determine previous month
    today = date.today().replace(day=1)
    if today.month == 1:
        year, month = today.year - 1, 12
    else:
        year, month = today.year, today.month - 1

    uc = get_generate_monthly_snapshot_use_case()
    user_ids = list(AccountModel.objects.values_list("user_id", flat=True).distinct())
    for user_id in user_ids:
        uc.execute(user_id=user_id, year=year, month=month)

    return {"snapshots": len(user_ids), "year": year, "month": month}
