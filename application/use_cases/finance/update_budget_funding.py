from application.dtos.finance import BudgetFundingResponse, UpdateBudgetFundingCommand
from domain.entities.finance import BudgetFundingAllocation
from domain.exceptions.finance import (
    BudgetFundingNotFoundError,
    BudgetPlanAccessForbiddenError,
    BudgetPlanNotFoundError,
    InvalidMoneyAmountError,
)
from domain.repositories.finance import BudgetPlanRepository


class UpdateBudgetFundingUseCase:
    def __init__(self, budget_plan_repo: BudgetPlanRepository) -> None:
        self._repo = budget_plan_repo

    def execute(self, cmd: UpdateBudgetFundingCommand) -> BudgetFundingResponse:
        existing = self._repo.get_funding_allocation(cmd.allocation_id)
        if existing is None:
            raise BudgetFundingNotFoundError(cmd.allocation_id)
        plan = self._repo.get_by_id(existing.plan_id)
        if plan is None:
            raise BudgetPlanNotFoundError()
        if plan.user_id != cmd.user_id:
            raise BudgetPlanAccessForbiddenError()
        if existing.plan_id != cmd.plan_id:
            raise BudgetFundingNotFoundError(cmd.allocation_id)
        if cmd.amount_usd <= 0:
            raise InvalidMoneyAmountError()
        updated = BudgetFundingAllocation(
            id=existing.id,
            plan_id=existing.plan_id,
            amount_usd=cmd.amount_usd,
            source=cmd.source,
            note=cmd.note,
        )
        self._repo.save_funding_allocation(updated)
        return BudgetFundingResponse(
            allocation_id=updated.id,
            plan_id=updated.plan_id,
            amount_usd=updated.amount_usd,
            source=updated.source,
            note=updated.note,
        )
