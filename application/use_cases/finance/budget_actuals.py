from decimal import Decimal
from uuid import UUID

from domain.entities.finance import BudgetPlan, TransactionType
from domain.repositories.finance import TransactionRepository


def get_budget_actuals_by_category(
    transaction_repo: TransactionRepository,
    user_id: UUID,
    plan: BudgetPlan,
) -> dict[UUID | None, Decimal]:
    """Return only expenses explicitly assigned to this budget plan."""
    start, end = plan.period_bounds()
    totals: dict[UUID | None, Decimal] = {}
    for tx in transaction_repo.list_by_user(user_id, limit=10000):
        if tx.type not in {TransactionType.EXPENSE, TransactionType.SAVINGS}:
            continue
        if tx.budget_plan_id != plan.id:
            continue
        amount_usd = tx.amount_usd
        if amount_usd is None:
            amount_usd = tx.amount / (tx.exchange_rate or Decimal("1"))
        category_key = tx.category_id if tx.type is TransactionType.EXPENSE else None
        totals[category_key] = totals.get(category_key, Decimal("0")) + amount_usd
    return totals


def get_unbudgeted_expenses_usd(
    transaction_repo: TransactionRepository,
    user_id: UUID,
    plan: BudgetPlan,
) -> Decimal:
    """Return expenses in the plan period that have no budget assignment."""
    start, end = plan.period_bounds()
    total = Decimal("0")
    for tx in transaction_repo.list_by_user(user_id, limit=10000):
        if (
            tx.type is TransactionType.EXPENSE
            and tx.budget_plan_id is None
            and start <= tx.date <= end
        ):
            amount_usd = tx.amount_usd
            if amount_usd is None:
                amount_usd = tx.amount / (tx.exchange_rate or Decimal("1"))
            total += amount_usd
    return total


def get_budget_cash_used_usd(
    transaction_repo: TransactionRepository,
    user_id: UUID,
    plan: BudgetPlan,
) -> Decimal:
    """Return assigned expenses plus net savings contributions in the plan period.

    General expenses must not reduce the residual of a specific budget. They
    are reported separately by ``get_unbudgeted_expenses_usd``.
    """
    start, end = plan.period_bounds()
    total = Decimal("0")
    for tx in transaction_repo.list_by_user(user_id, limit=10000):
        if tx.type is TransactionType.EXPENSE:
            if getattr(tx, "budget_plan_id", None) != plan.id:
                continue
        elif tx.type in {TransactionType.SAVINGS, TransactionType.SAVINGS_WITHDRAWAL}:
            if getattr(tx, "budget_plan_id", None) != plan.id and not (start <= tx.date <= end):
                continue
        else:
            continue
        amount_usd = tx.amount_usd
        if amount_usd is None:
            amount_usd = tx.amount / (tx.exchange_rate or Decimal("1"))
        total += -amount_usd if tx.type is TransactionType.SAVINGS_WITHDRAWAL else amount_usd
    return total
