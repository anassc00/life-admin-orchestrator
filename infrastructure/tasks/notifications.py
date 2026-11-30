"""BL1 — Celery tasks for in-app notification generation and cleanup.

Configure via Django admin › Periodic Tasks:
  - check_notifications_task:  cron 0 9 * * *   (daily at 9am)
  - cleanup_notifications_task: cron 0 3 1 * *   (monthly, 1st at 3am)
"""

from celery import shared_task


@shared_task(name="tasks.notifications.check_notifications")
def check_notifications_task() -> dict:
    """BL1 — Daily check: generate notifications for budget, invoices and savings."""
    from datetime import datetime, timedelta
    from decimal import Decimal
    from zoneinfo import ZoneInfo

    from application.dtos.finance import GetBudgetPlanQuery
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
    from infrastructure.django_app.models.notifications import NotificationModel

    create_uc = get_create_notification_use_case()
    today = datetime.now(ZoneInfo("America/Caracas")).date()
    created = 0

    user_ids = list(AccountModel.objects.values_list("user_id", flat=True).distinct())

    for user_id in user_ids:
        # ── 1. Budget exceeded ────────────────────────────────────────────────
        try:
            budget_summary = get_budget_vs_actual_summary_use_case().execute(
                GetBudgetPlanQuery(user_id=user_id, year=today.year, month=today.month)
            )
            if (
                budget_summary.budget_usd
                and budget_summary.total_expenses_usd > budget_summary.budget_usd * Decimal("0.9")
            ):
                pct = int(budget_summary.total_expenses_usd / budget_summary.budget_usd * 100)
                create_uc.execute(
                    user_id=user_id,
                    type=NotificationType.BUDGET_EXCEEDED,
                    title="Alerta de presupuesto",
                    body=f"Has usado el {pct}% de tu presupuesto mensual.",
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
                title="Factura próxima a vencer",
                body=f"La factura de {invoice.vendor} vence en {days_left} día(s).",
            )
            created += 1

        # ── 3. Savings goal milestone (≥ 100% reached) ───────────────────────
        goals = SavingsGoalModel.objects.filter(user_id=user_id, is_completed=False)
        for goal in goals:
            deposited = Decimal("0")
            deposits = SavingsDepositModel.objects.filter(goal_id=goal.id).values(
                "amount", "currency", "amount_usd", "entry_type"
            )
            for deposit in deposits:
                amount_usd = deposit["amount_usd"]
                if amount_usd is None:
                    if deposit["currency"] in {"USD", "USDT"}:
                        amount_usd = deposit["amount"]
                    else:
                        # VES requires a historical BCV snapshot; do not
                        # silently interpret an unmapped record as USD.
                        continue
                sign = Decimal("-1") if deposit["entry_type"] == "withdrawal" else Decimal("1")
                deposited += Decimal(str(amount_usd)) * sign
            if goal.target_amount_usd and deposited >= goal.target_amount_usd:
                if NotificationModel.objects.filter(
                    user_id=user_id,
                    type=NotificationType.SAVINGS_MILESTONE.value,
                    body__contains=f"[goal:{goal.id}]",
                ).exists():
                    continue
                create_uc.execute(
                    user_id=user_id,
                    type=NotificationType.SAVINGS_MILESTONE,
                    title="¡Meta de ahorro alcanzada!",
                    body=f'Alcanzaste tu meta "{goal.motive}". [goal:{goal.id}]',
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


@shared_task(name="tasks.notifications.review_ves_bank_fees")
def review_ves_bank_fees_task() -> dict:
    """Notify users on the last day to reconcile bank fees on VES accounts."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    from domain.entities.notifications import NotificationType
    from infrastructure.di import get_create_notification_use_case
    from infrastructure.django_app.models.finance import AccountModel
    from infrastructure.django_app.models.notifications import NotificationModel

    # Celery Beat is configured for Caracas, so derive the calendar date from
    # the same zone rather than the worker host's (often UTC) local date.
    today = datetime.now(ZoneInfo("America/Caracas")).date()
    tomorrow = today + timedelta(days=1)
    if tomorrow.month == today.month:
        return {"created": 0, "skipped": "not_month_end"}

    create_uc = get_create_notification_use_case()
    accounts = AccountModel.objects.values_list("user_id", "supported_currencies")
    user_ids = {user_id for user_id, currencies in accounts if "VES" in (currencies or [])}
    created = 0
    for user_id in user_ids:
        if NotificationModel.objects.filter(
            user_id=user_id,
            type=NotificationType.BANK_FEE_REVIEW.value,
            created_at__date=today,
        ).exists():
            continue
        create_uc.execute(
            user_id=user_id,
            type=NotificationType.BANK_FEE_REVIEW,
            title="Revisa las comisiones bancarias en VES",
            body="Revisa los estados de tus cuentas en VES y registra las diferencias por comisiones bancarias antes de cerrar el mes.",
        )
        from infrastructure.notifications.push import send_push_notification

        send_push_notification(
            user_id,
            title="Revisa las comisiones bancarias en VES",
            body="Revisa los estados de tus cuentas en VES y registra las diferencias por comisiones bancarias antes de cerrar el mes.",
            data={"type": NotificationType.BANK_FEE_REVIEW.value},
        )
        created += 1
    return {"created": created, "users_checked": len(user_ids)}
