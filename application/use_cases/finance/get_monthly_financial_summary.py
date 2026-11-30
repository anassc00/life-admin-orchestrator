from decimal import Decimal

from application.dtos.finance import (
    GetMonthlyFinancialSummaryQuery,
    MonthlyFinancialSummaryResponse,
)
from domain.repositories.finance import (
    BudgetPlanRepository,
    SavingsDepositRepository,
    TransactionRepository,
)


class GetMonthlyFinancialSummaryUseCase:
    def __init__(
        self,
        transaction_repo: TransactionRepository,
        savings_deposit_repo: SavingsDepositRepository,
        budget_plan_repo: BudgetPlanRepository | None = None,
    ) -> None:
        self._transaction_repo = transaction_repo
        self._savings_repo = savings_deposit_repo
        self._budget_repo = budget_plan_repo

    def execute(self, query: GetMonthlyFinancialSummaryQuery) -> MonthlyFinancialSummaryResponse:
        total_income_usd, total_expenses_usd = self._transaction_repo.get_monthly_totals_usd(
            query.user_id, query.year, query.month
        )
        total_savings_usd = self._savings_repo.get_monthly_savings_usd(
            query.user_id, query.year, query.month
        )
        budget_usd = Decimal("0")
        if self._budget_repo is not None:
            plan = self._budget_repo.get_by_user_and_period(
                query.user_id, query.year, query.month, "monthly", None
            )
            if plan is not None:
                budget_usd = plan.budget_usd
        balance_usd = total_income_usd - total_expenses_usd - total_savings_usd
        return MonthlyFinancialSummaryResponse(
            year=query.year,
            month=query.month,
            total_income_usd=total_income_usd,
            total_expenses_usd=total_expenses_usd,
            total_savings_usd=total_savings_usd,
            budget_usd=budget_usd,
            balance_usd=balance_usd,
        )
