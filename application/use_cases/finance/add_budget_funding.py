from application.dtos.finance import AddBudgetFundingCommand, BudgetFundingResponse
from domain.entities.finance import BudgetFundingAllocation
from domain.exceptions.finance import (
    BudgetPlanAccessForbiddenError,
    BudgetPlanNotFoundError,
    InvalidMoneyAmountError,
)
from domain.repositories.finance import BudgetPlanRepository


class AddBudgetFundingUseCase:
    def __init__(self, budget_plan_repo: BudgetPlanRepository) -> None:
        self._repo = budget_plan_repo

    def execute(self, cmd: AddBudgetFundingCommand) -> BudgetFundingResponse:
        plan = self._repo.get_by_id(cmd.plan_id)
        if plan is None:
            raise BudgetPlanNotFoundError()
        if plan.user_id != cmd.user_id:
            raise BudgetPlanAccessForbiddenError()
        if cmd.amount_usd <= 0:
            raise InvalidMoneyAmountError()

        allocation = BudgetFundingAllocation(
            plan_id=cmd.plan_id,
            amount_usd=cmd.amount_usd,
            source=cmd.source,
            note=cmd.note,
        )
        self._repo.save_funding_allocation(allocation)
        return BudgetFundingResponse(
            allocation_id=allocation.id,
            plan_id=allocation.plan_id,
            amount_usd=allocation.amount_usd,
            source=allocation.source,
            note=allocation.note,
        )
