from application.clock import local_date
from application.dtos.finance import PlannedItemResponse, SetPlannedItemCommand
from domain.entities.finance import PlannedItem
from domain.exceptions.finance import (
    BudgetPlanAccessForbiddenError,
    BudgetPlanClosedError,
    BudgetPlanNotFoundError,
    SavingsGoalNotFoundError,
)
from domain.repositories.finance import BudgetPlanRepository, SavingsGoalRepository


class SetPlannedItemUseCase:
    """Idempotent: creates or updates the planned item for a category within a plan."""

    def __init__(self, budget_plan_repo: BudgetPlanRepository, savings_goal_repo: SavingsGoalRepository | None = None) -> None:
        self._repo = budget_plan_repo
        self._goal_repo = savings_goal_repo

    def execute(self, cmd: SetPlannedItemCommand) -> PlannedItemResponse:
        plan = self._repo.get_by_id(cmd.plan_id)
        if plan is None:
            raise BudgetPlanNotFoundError()
        if plan.user_id != cmd.user_id:
            raise BudgetPlanAccessForbiddenError()
        if local_date() > plan.period_bounds()[1]:
            raise BudgetPlanClosedError()

        if cmd.savings_goal_id is not None:
            if cmd.category_id is not None:
                raise ValueError("Una partida de ahorro no puede tener categoría de gasto.")
            if self._goal_repo is not None:
                goal = self._goal_repo.get_by_id(cmd.savings_goal_id)
                if goal is None:
                    raise SavingsGoalNotFoundError(cmd.savings_goal_id)
                if goal.user_id != cmd.user_id:
                    raise BudgetPlanAccessForbiddenError()

        existing = self._repo.get_planned_item_by_category(cmd.plan_id, cmd.category_id, cmd.notes)
        if existing is not None and existing.savings_goal_id != cmd.savings_goal_id:
            existing = None
        if existing:
            updated = existing.model_copy(
                update={"planned_amount_usd": cmd.planned_amount_usd, "notes": cmd.notes}
            )
            self._repo.save_planned_items([updated])
            item = updated
        else:
            item = PlannedItem(
                plan_id=cmd.plan_id,
                category_id=cmd.category_id,
                savings_goal_id=cmd.savings_goal_id,
                planned_amount_usd=cmd.planned_amount_usd,
                notes=cmd.notes,
            )
            self._repo.save_planned_items([item])

        return PlannedItemResponse(
            item_id=item.id,
            plan_id=item.plan_id,
            category_id=item.category_id,
            savings_goal_id=item.savings_goal_id,
            planned_amount_usd=item.planned_amount_usd,
            notes=item.notes,
        )
