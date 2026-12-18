from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from domain.entities.finance import BudgetPlan, PlannedItem, TransactionType
from domain.repositories.finance import TransactionRepository


@dataclass(frozen=True)
class UnassignedBudgetActual:
    transaction_id: UUID
    category_id: UUID | None
    amount_usd: Decimal
    notes: str | None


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


def get_budget_actuals_by_planned_item(
    transaction_repo: TransactionRepository,
    user_id: UUID,
    plan: BudgetPlan,
    planned_items: list[PlannedItem],
) -> tuple[dict[UUID, Decimal], Decimal]:
    """Return actuals attributed to the exact planned item, plus unassigned actuals.

    New budget payments carry ``planned_item_id``.  Older transactions did not
    have that field, so they are matched conservatively by the full identity
    of a planned item: category/subcategory (``category_id``) and normalized
    note.  Ambiguous or unmatched legacy transactions remain unassigned and
    still count toward the plan total, but never inflate an individual row.
    """
    item_by_id = {item.id: item for item in planned_items if getattr(item, "id", None) is not None}
    legacy_candidates: dict[tuple[UUID | None, str], list[PlannedItem]] = {}
    category_candidates: dict[UUID | None, list[PlannedItem]] = {}
    for item in planned_items:
        item_id = getattr(item, "id", None)
        if item_id is None:
            continue
        key = (item.category_id, _normalize_note(item.notes))
        legacy_candidates.setdefault(key, []).append(item)
        category_candidates.setdefault(item.category_id, []).append(item)

    by_item: dict[UUID, Decimal] = {}
    unassigned = Decimal("0")
    for tx in transaction_repo.list_by_user(user_id, limit=10000):
        if tx.type not in {TransactionType.EXPENSE, TransactionType.SAVINGS}:
            continue
        if tx.budget_plan_id != plan.id:
            continue
        amount_usd = tx.amount_usd
        if amount_usd is None:
            amount_usd = tx.amount / (tx.exchange_rate or Decimal("1"))

        item = item_by_id.get(getattr(tx, "planned_item_id", None))
        if item is None:
            key = (
                tx.category_id if tx.type is TransactionType.EXPENSE else None,
                _normalize_note(_transaction_note(tx)),
            )
            candidates = legacy_candidates.get(key, [])
            if len(candidates) != 1:
                category_items = category_candidates.get(key[0], [])
                amount_matches = [item for item in category_items if item.planned_amount_usd == amount_usd]
                candidates = amount_matches if len(amount_matches) == 1 else candidates
            item = candidates[0] if len(candidates) == 1 else None

        if item is None:
            unassigned += amount_usd
        else:
            by_item[item.id] = by_item.get(item.id, Decimal("0")) + amount_usd
    return by_item, unassigned


def get_unassigned_budget_actual_details(
    transaction_repo: TransactionRepository,
    user_id: UUID,
    plan: BudgetPlan,
    planned_items: list[PlannedItem],
) -> list[UnassignedBudgetActual]:
    """Return assigned transactions that cannot be attributed to a planned row.

    They remain visible in the budget detail instead of disappearing from the
    category list. The caller renders them as zero-planned, already-spent rows.
    """
    item_by_id = {item.id: item for item in planned_items}
    legacy_candidates: dict[tuple[UUID | None, str], list[PlannedItem]] = {}
    category_candidates: dict[UUID | None, list[PlannedItem]] = {}
    for item in planned_items:
        key = (item.category_id, _normalize_note(item.notes))
        legacy_candidates.setdefault(key, []).append(item)
        category_candidates.setdefault(item.category_id, []).append(item)

    result: list[UnassignedBudgetActual] = []
    for tx in transaction_repo.list_by_user(user_id, limit=10000):
        if tx.type not in {TransactionType.EXPENSE, TransactionType.SAVINGS}:
            continue
        if tx.budget_plan_id != plan.id:
            continue
        if item_by_id.get(getattr(tx, "planned_item_id", None)) is not None:
            continue

        amount_usd = tx.amount_usd
        if amount_usd is None:
            amount_usd = tx.amount / (tx.exchange_rate or Decimal("1"))
        category_id = tx.category_id if tx.type is TransactionType.EXPENSE else None
        key = (category_id, _normalize_note(_transaction_note(tx)))
        candidates = legacy_candidates.get(key, [])
        if len(candidates) != 1:
            amount_matches = [
                item
                for item in category_candidates.get(category_id, [])
                if item.planned_amount_usd == amount_usd
            ]
            candidates = amount_matches if len(amount_matches) == 1 else candidates
        if len(candidates) == 1:
            continue

        transaction_id = getattr(tx, "id", None)
        if transaction_id is None:
            continue

        result.append(
            UnassignedBudgetActual(
                transaction_id=transaction_id,
                category_id=category_id,
                amount_usd=amount_usd,
                notes=_transaction_note(tx),
            )
        )
    return result


def _normalize_note(note: str | None) -> str:
    return " ".join((note or "").strip().casefold().split())


def _transaction_note(transaction) -> str | None:
    return getattr(transaction, "notes", None) or getattr(transaction, "description", None)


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
