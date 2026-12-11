"""Budget notifications triggered immediately after budget-related changes."""

from decimal import Decimal
from uuid import UUID

from domain.entities.finance import TransactionType
from domain.entities.notifications import NotificationType


def notify_budget_overrun(
    user_id: UUID,
    plan_id: UUID,
    category_id: UUID | None = None,
    planned_item_id: UUID | None = None,
) -> bool:
    """Notify when assigned spending exceeds its planned amount.

    The notification is best effort: a failure to deliver a push must never
    make the financial operation fail after it has already been persisted.
    """
    from infrastructure.di import get_create_notification_use_case
    from infrastructure.notifications.push import send_push_notification
    from infrastructure.repositories.finance import (
        DjangoBudgetPlanRepository,
        DjangoTransactionRepository,
    )

    plan_repo = DjangoBudgetPlanRepository()
    transaction_repo = DjangoTransactionRepository()
    plan = plan_repo.get_by_id(plan_id)
    if plan is None:
        return False

    planned_items = plan_repo.list_planned_items(plan_id)
    selected_item = next((item for item in planned_items if item.id == planned_item_id), None)
    if selected_item is not None:
        planned = selected_item.planned_amount_usd
    else:
        matching_items = [item for item in planned_items if item.category_id == category_id]
        planned = sum((item.planned_amount_usd for item in matching_items), Decimal("0"))
    actual = Decimal("0")
    for transaction in transaction_repo.list_by_user(user_id, limit=10000):
        if (
            transaction.type is TransactionType.EXPENSE
            and transaction.budget_plan_id == plan_id
            and transaction.category_id == category_id
            and (
                transaction.planned_item_id == planned_item_id
                if planned_item_id is not None
                else transaction.planned_item_id is None
            )
        ):
            actual += transaction.amount_usd or (
                transaction.amount / (transaction.exchange_rate or Decimal("1"))
            )

    if actual <= planned:
        return False

    title = "Presupuesto excedido"
    body = (
        f"Un gasto del presupuesto superó lo planificado: "
        f"USD {actual:.2f} gastado de USD {planned:.2f}."
    )
    create_uc = get_create_notification_use_case()
    create_uc.execute(
        user_id=user_id,
        type=NotificationType.BUDGET_EXCEEDED,
        title=title,
        body=body,
    )
    send_push_notification(
        user_id,
        title=title,
        body=body,
        data={
            "type": NotificationType.BUDGET_EXCEEDED.value,
            "budget_plan_id": str(plan_id),
            "category_id": str(category_id) if category_id else None,
        },
    )
    return True
