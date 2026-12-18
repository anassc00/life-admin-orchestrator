from decimal import Decimal

from application.dtos.finance import BudgetVsActualSummaryResponse, GetBudgetPlanQuery
from application.use_cases.finance.budget_actuals import (
    get_budget_actuals_by_planned_item,
    get_budget_cash_used_usd,
    get_unbudgeted_expenses_usd,
)
from domain.exceptions.finance import BudgetPlanNotFoundError
from domain.repositories.finance import BudgetPlanRepository, TransactionRepository


class GetBudgetVsActualSummaryUseCase:
    """Lightweight summary for dashboard: total planned vs actual, % executed, over-budget categories."""

    def __init__(
        self,
        budget_plan_repo: BudgetPlanRepository,
        transaction_repo: TransactionRepository,
    ) -> None:
        self._plan_repo = budget_plan_repo
        self._tx_repo = transaction_repo

    def execute(self, query: GetBudgetPlanQuery) -> BudgetVsActualSummaryResponse:
        plan = self._plan_repo.get_by_user_and_period(
            query.user_id,
            query.year,
            query.month,
            query.period_type.value,
            query.biweekly_period,
        )
        if plan is None:
            raise BudgetPlanNotFoundError(query.year, query.month)

        items = self._plan_repo.list_planned_items(plan.id)
        actual_by_item, unassigned_actual = get_budget_actuals_by_planned_item(
            self._tx_repo, query.user_id, plan, items
        )
        unbudgeted_expenses_usd = get_unbudgeted_expenses_usd(self._tx_repo, query.user_id, plan)
        cash_used_usd = get_budget_cash_used_usd(self._tx_repo, query.user_id, plan)
        funding_allocations = self._plan_repo.list_funding_allocations(plan.id)
        available_funds_usd = sum(
            (allocation.amount_usd for allocation in funding_allocations), Decimal("0")
        )
        if not funding_allocations:
            available_funds_usd = plan.budget_usd

        total_planned = sum((i.planned_amount_usd for i in items), Decimal("0"))
        total_actual = sum(actual_by_item.values(), Decimal("0")) + unassigned_actual
        pct_executed = (
            (total_actual / total_planned * 100).quantize(Decimal("0.01"))
            if total_planned > 0
            else Decimal("0")
        )
        over_budget_count = sum(
            1
            for item in items
            if actual_by_item.get(getattr(item, "id", None), Decimal("0"))
            > item.planned_amount_usd
        )

        return BudgetVsActualSummaryResponse(
            plan_id=plan.id,
            year=plan.year,
            month=plan.month,
            budget_usd=plan.budget_usd,
            total_planned_usd=total_planned,
            total_actual_usd=total_actual,
            pct_executed=pct_executed,
            over_budget_categories=over_budget_count,
            available_funds_usd=available_funds_usd,
            planned_residual_usd=total_planned - total_actual,
            funded_residual_usd=available_funds_usd - cash_used_usd,
            budget_residual_usd=plan.budget_usd - total_actual,
            unbudgeted_expenses_usd=unbudgeted_expenses_usd,
        )
