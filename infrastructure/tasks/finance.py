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
