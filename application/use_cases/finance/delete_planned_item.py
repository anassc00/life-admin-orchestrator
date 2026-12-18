from application.dtos.finance import DeletePlannedItemCommand
from domain.entities.finance import TransactionType
from domain.exceptions.finance import (
    BudgetPlanAccessForbiddenError,
    BudgetPlanNotFoundError,
    PlannedItemAlreadyUsedError,
    PlannedItemNotFoundError,
)
from domain.repositories.finance import BudgetPlanRepository, TransactionRepository


class DeletePlannedItemUseCase:
    def __init__(self, budget_plan_repo: BudgetPlanRepository, transaction_repo: TransactionRepository | None = None) -> None:
        self._repo = budget_plan_repo
        self._tx_repo = transaction_repo

    def execute(self, cmd: DeletePlannedItemCommand) -> dict:
        plan = self._repo.get_by_id(cmd.plan_id)
        if plan is None:
            raise BudgetPlanNotFoundError()
        if plan.user_id != cmd.user_id:
            raise BudgetPlanAccessForbiddenError()

        if cmd.item_id is not None:
            item = next(
                (candidate for candidate in self._repo.list_planned_items(cmd.plan_id) if candidate.id == cmd.item_id),
                None,
            )
        else:
            item = self._repo.get_planned_item_by_category(cmd.plan_id, cmd.category_id)
        if item is None:
            raise PlannedItemNotFoundError()

        if self._tx_repo is not None:
            used = any(
                (
                    tx.type is TransactionType.SAVINGS
                    and tx.budget_plan_id == cmd.plan_id
                    and _transaction_matches_item(tx, item)
                )
                if item.savings_goal_id
                else (
                    tx.type is TransactionType.EXPENSE
                    and tx.budget_plan_id == cmd.plan_id
                    and _transaction_matches_item(tx, item)
                )
                for tx in self._tx_repo.list_by_user(cmd.user_id, limit=10000)
            )
            if used:
                raise PlannedItemAlreadyUsedError()

        self._repo.delete_planned_item(item.id)
        return {"deleted": True, "item_id": item.id}


def _transaction_matches_item(transaction, item) -> bool:
    planned_item_id = getattr(transaction, "planned_item_id", None)
    if planned_item_id is not None:
        return planned_item_id == item.id

    if transaction.category_id != item.category_id:
        return False
    transaction_note = transaction.notes or transaction.description or ""
    prefix = "pago presupuestado:"
    if transaction_note.casefold().startswith(prefix):
        transaction_note = ""
    return _normalize(transaction_note) == _normalize(item.notes)


def _normalize(value: str | None) -> str:
    return " ".join((value or "").strip().casefold().split())
