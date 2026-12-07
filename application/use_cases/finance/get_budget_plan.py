from decimal import Decimal

from application.dtos.finance import (
    BudgetFundingResponse,
    BudgetPlanDetailResponse,
    BudgetPlanItemDetailResponse,
    GetBudgetPlanQuery,
)
from application.use_cases.finance.budget_actuals import (
    get_budget_actuals_by_category,
    get_budget_cash_used_usd,
)
from domain.exceptions.finance import BudgetPlanAccessForbiddenError, BudgetPlanNotFoundError
from domain.repositories.finance import (
    BudgetPlanRepository,
    ExpenseCategoryRepository,
    TransactionRepository,
)


class GetBudgetPlanUseCase:
    """Return the budget plan with planned vs actual per category and deviation."""

    def __init__(
        self,
        budget_plan_repo: BudgetPlanRepository,
        transaction_repo: TransactionRepository,
        category_repo: ExpenseCategoryRepository,
    ) -> None:
        self._plan_repo = budget_plan_repo
        self._tx_repo = transaction_repo
        self._cat_repo = category_repo

    def execute(self, query: GetBudgetPlanQuery) -> BudgetPlanDetailResponse:
        plan = self._plan_repo.get_by_user_and_period(
            query.user_id,
            query.year,
            query.month,
            query.period_type.value,
            query.biweekly_period,
        )
        if plan is None:
            raise BudgetPlanNotFoundError(query.year, query.month)
        if plan.user_id != query.user_id:
            raise BudgetPlanAccessForbiddenError()

        items = self._plan_repo.list_planned_items(plan.id)
        funding_allocations = self._plan_repo.list_funding_allocations(plan.id)
        actual_by_category = self._actual_by_category(plan, query.user_id)
        cash_used_usd = get_budget_cash_used_usd(self._tx_repo, query.user_id, plan)

        detail_items = []
        total_planned = Decimal("0")
        total_actual = sum(actual_by_category.values(), Decimal("0"))
        available_funds = (
            sum((a.amount_usd for a in funding_allocations), Decimal("0"))
            if funding_allocations
            else plan.budget_usd
        )

        for item in items:
            actual_usd = actual_by_category.get(item.category_id, Decimal("0"))
            deviation_usd = item.planned_amount_usd - actual_usd
            deviation_pct = (
                (actual_usd / item.planned_amount_usd * 100)
                if item.planned_amount_usd > 0
                else Decimal("0")
            )
            over_budget = actual_usd > item.planned_amount_usd

            # Resolve category name
            category_name = None
            if item.category_id:
                cat = self._cat_repo.get_by_id(item.category_id)
                category_name = cat.name if cat else None

            detail_items.append(
                BudgetPlanItemDetailResponse(
                    item_id=item.id,
                    category_id=item.category_id,
                    savings_goal_id=item.savings_goal_id,
                    category_name=category_name,
                    planned_usd=item.planned_amount_usd,
                    actual_usd=actual_usd,
                    deviation_usd=deviation_usd,
                    deviation_pct=deviation_pct.quantize(Decimal("0.01")),
                    over_budget=over_budget,
                    notes=item.notes,
                )
            )
            total_planned += item.planned_amount_usd

        return BudgetPlanDetailResponse(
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
            available_funds_usd=available_funds,
            funding_allocations=[
                BudgetFundingResponse(
                    allocation_id=allocation.id,
                    plan_id=allocation.plan_id,
                    amount_usd=allocation.amount_usd,
                    source=allocation.source,
                    note=allocation.note,
                )
                for allocation in funding_allocations
            ],
            total_planned_usd=total_planned,
            total_actual_usd=total_actual,
            planned_residual_usd=total_planned - total_actual,
            funded_residual_usd=(available_funds - cash_used_usd),
            budget_residual_usd=plan.budget_usd - total_actual,
            items=detail_items,
        )

    def _actual_by_category(self, plan, user_id) -> dict:
        return get_budget_actuals_by_category(self._tx_repo, user_id, plan)
