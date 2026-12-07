from application.dtos.finance import MovePlannedItemCommand, PlannedItemResponse
from domain.entities.finance import PlannedItem
from domain.exceptions.finance import (
    BudgetPlanAccessForbiddenError,
    BudgetPlanNotFoundError,
    PlannedItemAlreadyExistsError,
    PlannedItemNotFoundError,
)
from domain.repositories.finance import BudgetPlanRepository


class MovePlannedItemUseCase:
    def __init__(self, budget_plan_repo: BudgetPlanRepository) -> None:
        self._repo = budget_plan_repo

    def execute(self, cmd: MovePlannedItemCommand) -> PlannedItemResponse:
        source = self._repo.get_by_id(cmd.source_plan_id)
        destination = self._repo.get_by_id(cmd.destination_plan_id)
        if source is None or destination is None:
            raise BudgetPlanNotFoundError()
        if source.user_id != cmd.user_id or destination.user_id != cmd.user_id:
            raise BudgetPlanAccessForbiddenError()
        if source.id == destination.id:
            raise PlannedItemAlreadyExistsError()

        item = next(
            (item for item in self._repo.list_planned_items(source.id) if item.id == cmd.item_id),
            None,
        )
        if item is None:
            raise PlannedItemNotFoundError()
        if self._repo.get_planned_item_by_category(destination.id, item.category_id, item.notes):
            raise PlannedItemAlreadyExistsError()

        moved = PlannedItem(
            plan_id=destination.id,
            category_id=item.category_id,
            savings_goal_id=item.savings_goal_id,
            planned_amount_usd=item.planned_amount_usd,
            notes=item.notes,
        )
        self._repo.save_planned_items([moved])
        self._repo.delete_planned_item(item.id)
        return PlannedItemResponse(
            item_id=moved.id,
            plan_id=moved.plan_id,
            category_id=moved.category_id,
            planned_amount_usd=moved.planned_amount_usd,
            notes=moved.notes,
        )
