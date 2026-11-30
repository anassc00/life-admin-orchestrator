from application.dtos.finance import BudgetPlanCreatedResponse, CreateBudgetPlanCommand
from domain.entities.finance import BudgetPlan
from domain.exceptions.finance import (
    BudgetPlanAlreadyExistsError,
    InvalidBudgetFundingReferenceError,
    InvalidBudgetPeriodError,
)
from domain.repositories.finance import BudgetPlanRepository


class CreateBudgetPlanUseCase:
    def __init__(self, budget_plan_repo: BudgetPlanRepository) -> None:
        self._repo = budget_plan_repo

    def execute(self, cmd: CreateBudgetPlanCommand) -> BudgetPlanCreatedResponse:
        if cmd.period_type.value == "biweekly" and cmd.biweekly_period not in (1, 2):
            raise InvalidBudgetPeriodError()
        if cmd.period_type.value == "monthly" and cmd.biweekly_period is not None:
            raise InvalidBudgetPeriodError()
        if (cmd.funding_reference_year is None) != (cmd.funding_reference_month is None):
            raise InvalidBudgetFundingReferenceError()
        funding_year = cmd.funding_reference_year
        funding_month = cmd.funding_reference_month
        if funding_year is None and funding_month is None:
            funding_year, funding_month = (
                (cmd.year - 1, 12) if cmd.month == 1 else (cmd.year, cmd.month - 1)
            )
        existing = self._repo.get_by_user_and_period(
            cmd.user_id,
            cmd.year,
            cmd.month,
            cmd.period_type.value,
            cmd.biweekly_period,
        )
        if existing:
            raise BudgetPlanAlreadyExistsError(cmd.year, cmd.month)

        plan = BudgetPlan(
            user_id=cmd.user_id,
            year=cmd.year,
            month=cmd.month,
            budget_usd=cmd.budget_usd,
            income_usd=cmd.income_usd,
            period_type=cmd.period_type,
            biweekly_period=cmd.biweekly_period,
            funding_reference_year=funding_year,
            funding_reference_month=funding_month,
        )
        self._repo.save(plan)
        return BudgetPlanCreatedResponse(
            plan_id=plan.id,
            user_id=plan.user_id,
            year=plan.year,
            month=plan.month,
            budget_usd=plan.budget_usd,
            income_usd=plan.income_usd,
            period_type=plan.period_type,
            biweekly_period=plan.biweekly_period,
            funding_reference_year=plan.funding_reference_year,
            funding_reference_month=plan.funding_reference_month,
        )
