from application.dtos.finance import DeleteBudgetFundingCommand
from domain.exceptions.finance import (
    BudgetFundingNotFoundError,
    BudgetPlanAccessForbiddenError,
    BudgetPlanNotFoundError,
)
from domain.repositories.finance import BudgetPlanRepository


class DeleteBudgetFundingUseCase:
    def __init__(self, budget_plan_repo: BudgetPlanRepository) -> None:
        self._repo = budget_plan_repo

    def execute(self, cmd: DeleteBudgetFundingCommand) -> None:
        allocation = self._repo.get_funding_allocation(cmd.allocation_id)
        if allocation is None:
            raise BudgetFundingNotFoundError(cmd.allocation_id)
        plan = self._repo.get_by_id(allocation.plan_id)
        if plan is None:
            raise BudgetPlanNotFoundError()
        if plan.user_id != cmd.user_id:
            raise BudgetPlanAccessForbiddenError()
        if allocation.plan_id != cmd.plan_id:
            raise BudgetFundingNotFoundError(cmd.allocation_id)
        self._repo.delete_funding_allocation(allocation.id)
