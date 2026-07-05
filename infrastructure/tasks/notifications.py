"""BL1 — Celery tasks for in-app notification generation and cleanup.

Configure via Django admin › Periodic Tasks:
  - check_notifications_task:  cron 0 9 * * *   (daily at 9am)
  - cleanup_notifications_task: cron 0 3 1 * *   (monthly, 1st at 3am)
"""

from celery import shared_task


@shared_task(name="tasks.notifications.check_notifications")
def check_notifications_task() -> dict:
    """BL1 — Daily check: generate notifications for budget, invoices and savings."""
    from datetime import date, timedelta
    from decimal import Decimal

    from domain.entities.notifications import NotificationType
    from infrastructure.di import (
        get_budget_vs_actual_summary_use_case,
        get_create_notification_use_case,
    )
    from infrastructure.django_app.models.finance import (
        AccountModel,
        InvoiceModel,
        SavingsDepositModel,
        SavingsGoalModel,
    )

    create_uc = get_create_notification_use_case()
    today = date.today()
    created = 0

    user_ids = list(AccountModel.objects.values_list("user_id", flat=True).distinct())

    for user_id in user_ids:
        # ── 1. Budget exceeded ────────────────────────────────────────────────
        try:
            budget_summary = get_budget_vs_actual_summary_use_case().execute(
                user_id=user_id, year=today.year, month=today.month
            )
            if (
                budget_summary.budget_usd
                and budget_summary.total_expenses_usd > budget_summary.budget_usd * Decimal("0.9")
            ):
                pct = int(budget_summary.total_expenses_usd / budget_summary.budget_usd * 100)
                create_uc.execute(
                    user_id=user_id,
                    type=NotificationType.BUDGET_EXCEEDED,
                    title="Budget alert",
                    body=f"You've used {pct}% of your monthly budget.",
                )
                created += 1
        except Exception:
            pass

        # ── 2. Invoice due in ≤ 3 days ────────────────────────────────────────
        deadline = today + timedelta(days=3)
        due_invoices = InvoiceModel.objects.filter(
            user_id=user_id, is_paid=False, due_date__lte=deadline, due_date__gte=today
        )
        for invoice in due_invoices:
            days_left = (invoice.due_date - today).days
            create_uc.execute(
                user_id=user_id,
                type=NotificationType.INVOICE_DUE,
                title="Invoice due soon",
                body=f"Invoice from {invoice.vendor} is due in {days_left} day(s).",
            )
            created += 1

        # ── 3. Savings goal milestone (≥ 100% reached) ───────────────────────
        goals = SavingsGoalModel.objects.filter(user_id=user_id, is_completed=False)
        for goal in goals:
            total_deposited = SavingsDepositModel.objects.filter(
                goal_id=goal.id, currency="USD"
            ).aggregate(total=__import__("django.db.models", fromlist=["Sum"]).Sum("amount"))
            deposited = total_deposited["total"] or Decimal("0")
            if goal.target_amount_usd and deposited >= goal.target_amount_usd:
                create_uc.execute(
                    user_id=user_id,
                    type=NotificationType.SAVINGS_MILESTONE,
                    title="Savings goal reached!",
                    body=f'You\'ve reached your goal "{goal.motive}".',
                )
                created += 1

    return {"created": created, "users_checked": len(user_ids)}


@shared_task(name="tasks.notifications.cleanup_old_notifications")
def cleanup_notifications_task() -> dict:
    """BL1 — Delete notifications older than 90 days."""
    from datetime import UTC, datetime, timedelta

    from infrastructure.repositories.notifications import DjangoNotificationRepository

    cutoff = datetime.now(tz=UTC) - timedelta(days=90)
    deleted = DjangoNotificationRepository().delete_older_than(cutoff)
    return {"deleted": deleted}
