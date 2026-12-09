from application.clock import local_date
from application.dtos.finance import BudgetPlanCreatedResponse, UpdateBudgetPlanCommand
from domain.exceptions.finance import (
    BudgetPlanAccessForbiddenError,
    BudgetPlanClosedError,
    BudgetPlanNotFoundError,
    InvalidMoneyAmountError,
)
from domain.repositories.finance import BudgetPlanRepository


class UpdateBudgetPlanUseCase:
    def __init__(self, budget_plan_repo: BudgetPlanRepository) -> None:
        self._repo = budget_plan_repo

    def execute(self, cmd: UpdateBudgetPlanCommand) -> BudgetPlanCreatedResponse:
        plan = self._repo.get_by_id(cmd.plan_id)
        if plan is None:
            raise BudgetPlanNotFoundError()
        if plan.user_id != cmd.user_id:
            raise BudgetPlanAccessForbiddenError()
        if local_date() > plan.period_bounds()[1]:
            raise BudgetPlanClosedError()
        if cmd.budget_usd <= 0:
            raise InvalidMoneyAmountError()

        updated = plan.model_copy(update={"budget_usd": cmd.budget_usd})
        self._repo.save(updated)
        return BudgetPlanCreatedResponse(
            plan_id=updated.id,
            user_id=updated.user_id,
            year=updated.year,
            month=updated.month,
            budget_usd=updated.budget_usd,
            income_usd=updated.income_usd,
            period_type=updated.period_type,
            biweekly_period=updated.biweekly_period,
            funding_reference_year=updated.funding_reference_year,
            funding_reference_month=updated.funding_reference_month,
        )
