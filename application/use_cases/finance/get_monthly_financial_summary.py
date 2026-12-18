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
        if (
            query.income_start_date is not None
            and query.period_start_date is not None
            and query.period_end_date is not None
        ):
            total_income_usd = self._income_usd_for_period(
                query.user_id, query.income_start_date, query.period_end_date
            )
            _, total_expenses_usd = self._transaction_repo.get_totals_usd_between_dates(
                query.user_id, query.period_start_date, query.period_end_date
            )
            total_savings_usd = self._savings_repo.get_savings_usd_between_dates(
                query.user_id, query.period_start_date, query.period_end_date
            )
        else:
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
            period_start_date=query.period_start_date,
            period_end_date=query.period_end_date,
            has_data=any(value != Decimal("0") for value in (total_income_usd, total_expenses_usd, total_savings_usd)),
        )

    def _income_usd_for_period(self, user_id, start, end) -> Decimal:
        """Use the selected budget period when an income has one assigned."""
        if self._budget_repo is None:
            total, _ = self._transaction_repo.get_totals_usd_between_dates(user_id, start, end)
            return total
        total = Decimal("0")
        for transaction in self._transaction_repo.list_by_user(user_id, limit=10000):
            if transaction.type.value != "income":
                continue
            applies_to_period = start <= transaction.date <= end
            if transaction.budget_plan_id and self._budget_repo is not None:
                plan = self._budget_repo.get_by_id(transaction.budget_plan_id)
                if plan is not None:
                    plan_start, plan_end = plan.period_bounds()
                    applies_to_period = start <= plan_start and plan_end <= end
            if applies_to_period:
                total += transaction.amount_usd or (
                    transaction.amount / (transaction.exchange_rate or Decimal("1"))
                )
        return total
