import calendar
from datetime import UTC, date, datetime
from uuid import UUID

from application.clock import local_date
from application.dtos.finance import (
    FinanceDashboardResponse,
    GetBudgetPlanQuery,
    GetMonthlyFinancialSummaryQuery,
    GetSavingsGoalsQuery,
)
from application.use_cases.finance.get_budget_vs_actual_summary import (
    GetBudgetVsActualSummaryUseCase,
)
from application.use_cases.finance.get_finance_trend import GetFinanceTrendUseCase
from application.use_cases.finance.get_monthly_financial_summary import (
    GetMonthlyFinancialSummaryUseCase,
)
from application.use_cases.finance.get_net_worth import GetNetWorthUseCase
from application.use_cases.finance.get_savings_dashboard import GetSavingsDashboardUseCase
from application.use_cases.finance.get_upcoming_invoices import GetUpcomingInvoicesUseCase
from domain.entities.finance import BudgetPeriodType, RateSource
from domain.exceptions.finance import BudgetPlanNotFoundError
from domain.repositories.finance import (
    AccountRepository,
    BudgetPlanRepository,
    DebtRepository,
    ExpenseCategoryRepository,
    InvoiceRepository,
    MarketRateRepository,
    SavingsDepositRepository,
    SavingsGoalRepository,
    TransactionRepository,
)


class GetFinanceDashboardUseCase:
    """Single endpoint aggregating all dashboard data in one call (DH1)."""

    def __init__(
        self,
        account_repo: AccountRepository,
        transaction_repo: TransactionRepository,
        savings_goal_repo: SavingsGoalRepository,
        savings_deposit_repo: SavingsDepositRepository,
        invoice_repo: InvoiceRepository,
        budget_plan_repo: BudgetPlanRepository,
        category_repo: ExpenseCategoryRepository,
        debt_repo: DebtRepository,
        market_rate_repo: MarketRateRepository | None = None,
    ) -> None:
        self._net_worth_uc = GetNetWorthUseCase(account_repo, debt_repo, market_rate_repo)
        self._trend_uc = GetFinanceTrendUseCase(transaction_repo)
        self._summary_uc = GetMonthlyFinancialSummaryUseCase(
            transaction_repo,
            savings_deposit_repo,
            budget_plan_repo,
        )
        self._savings_dashboard_uc = GetSavingsDashboardUseCase(
            savings_goal_repo, savings_deposit_repo, transaction_repo
        )
        self._invoices_uc = GetUpcomingInvoicesUseCase(invoice_repo)
        self._budget_uc = GetBudgetVsActualSummaryUseCase(budget_plan_repo, transaction_repo)
        self._market_rate_repo = market_rate_repo

    def execute(
        self,
        user_id: UUID,
        period_start: date | None = None,
        period_end: date | None = None,
    ) -> FinanceDashboardResponse:
        today = local_date()
        if period_start is None or period_end is None:
            year, month = today.year, today.month
            if today.day <= 15:
                period_start = date(year, month, 1)
                period_end = date(year, month, 15)
            else:
                period_start = date(year, month, 16)
                period_end = date(year, month, calendar.monthrange(year, month)[1])
        if period_end < period_start:
            raise ValueError("El período final no puede ser anterior al inicial.")

        year, month = period_start.year, period_start.month
        income_start = period_start
        if period_start.day == 1 and period_end.day == 15:
            previous_year, previous_month = (year - 1, 12) if month == 1 else (year, month - 1)
            income_start = date(previous_year, previous_month, 16)
        elif period_start.day == 16 and period_end.day == calendar.monthrange(year, month)[1]:
            income_start = date(year, month, 1)

        latest_rates = self._market_rate_repo.list_latest_all() if self._market_rate_repo else []
        bcv_rate = next(
            (
                rate.rate
                for rate in latest_rates
                if rate.source is RateSource.BCV
                and rate.currency_pair == "USD/VES"
                and rate.status == "success"
                and rate.rate is not None
                and rate.rate > 0
            ),
            None,
        )
        net_worth = self._net_worth_uc.execute(user_id, bcv_rate=bcv_rate)
        monthly_summary = self._summary_uc.execute(
            GetMonthlyFinancialSummaryQuery(
                user_id=user_id,
                year=year,
                month=month,
                income_start_date=income_start,
                period_start_date=period_start,
                period_end_date=period_end,
            )
        )
        savings_overview = self._savings_dashboard_uc.execute(GetSavingsGoalsQuery(user_id=user_id))
        upcoming_invoices = self._invoices_uc.execute(user_id)

        # Budget status is optional — may not have a plan for this month
        budget_status = None
        try:
            is_first_half = period_start.day == 1 and period_end.day == 15
            is_second_half = period_start.day == 16 and period_end.day == calendar.monthrange(year, month)[1]
            budget_period_type = BudgetPeriodType.BIWEEKLY if is_first_half or is_second_half else BudgetPeriodType.MONTHLY
            budget_status = self._budget_uc.execute(
                GetBudgetPlanQuery(
                    user_id=user_id,
                    year=year,
                    month=month,
                    period_type=budget_period_type,
                    biweekly_period=1 if is_first_half else 2 if is_second_half else None,
                )
            )
        except BudgetPlanNotFoundError:
            pass

        return FinanceDashboardResponse(
            # Inicio shows the total held in accounts, without subtracting debts.
            net_worth_usd=net_worth.gross_assets_usd,
            accounts=net_worth.accounts,
            monthly_summary=monthly_summary,
            budget_status=budget_status,
            savings_overview=savings_overview,
            upcoming_invoices=upcoming_invoices.invoices[:5],  # top 5 upcoming
            conversion_reference=[
                {
                    "source": rate.source.value,
                    "currency_pair": rate.currency_pair,
                    "rate": rate.rate,
                    "fetched_at": rate.fetched_at,
                }
                for rate in latest_rates
                if rate.status == "success" and rate.rate is not None
            ],
            generated_at=datetime.now(tz=UTC),
        )
