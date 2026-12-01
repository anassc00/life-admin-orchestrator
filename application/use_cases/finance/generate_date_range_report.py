from datetime import timedelta
from decimal import Decimal

from application.dtos.finance import (
    DateRangeReportDay,
    DateRangeReportMonth,
    DateRangeReportQuery,
    DateRangeReportResponse,
)
from domain.entities.finance import Currency, RateSource, TransactionType
from domain.exceptions.finance import InvalidDateRangeError
from domain.repositories.finance import (
    AccountRepository,
    BudgetPlanRepository,
    MarketRateRepository,
    SavingsDepositRepository,
    SavingsGoalRepository,
    TransactionRepository,
)


class GenerateDateRangeReportUseCase:
    MAX_DAYS = 366

    def __init__(
        self,
        transaction_repo: TransactionRepository,
        market_rate_repo: MarketRateRepository,
        budget_repo: BudgetPlanRepository | None = None,
        goal_repo: SavingsGoalRepository | None = None,
        deposit_repo: SavingsDepositRepository | None = None,
        account_repo: AccountRepository | None = None,
    ) -> None:
        self._tx_repo = transaction_repo
        self._rate_repo = market_rate_repo
        self._budget_repo = budget_repo
        self._goal_repo = goal_repo
        self._deposit_repo = deposit_repo
        self._account_repo = account_repo

    def execute(self, query: DateRangeReportQuery) -> DateRangeReportResponse:
        if query.end_date < query.start_date:
            raise InvalidDateRangeError("La fecha final no puede ser anterior a la fecha inicial.")
        if (query.end_date - query.start_date).days > self.MAX_DAYS:
            raise InvalidDateRangeError("El período del informe no puede superar un año.")

        rate, conversion_reference = self._target_rate(query.currency)
        reference_rates = [
            {
                "source": item.source.value if hasattr(item.source, "value") else str(item.source),
                "pair": item.currency_pair,
                "rate": str(item.rate) if item.rate is not None else None,
                "observed_at": item.fetched_at.isoformat(),
                "status": item.status,
                "error": item.error,
            }
            for item in (self._rate_repo.list_latest_all() or [])
        ]
        transactions = self._tx_repo.list_by_user(query.user_id)
        budget_totals = self._budget_totals(query, transactions, rate)
        savings_goals = self._savings_goals(query)
        account_balances = self._account_balances(query, rate)
        months: dict[tuple[int, int], dict[str, Decimal]] = {}
        days: dict[object, dict[str, Decimal]] = {}
        categories: dict[str, Decimal] = {}
        original_totals: dict[str, dict[str, Decimal]] = {}
        exchange_totals: dict[str, dict[str, Decimal]] = {}
        for tx in transactions:
            if not (query.start_date <= tx.date <= query.end_date):
                continue
            currency_name = tx.currency.value if hasattr(tx.currency, "value") else str(tx.currency)
            if not self._has_safe_conversion(tx, currency_name):
                # Legacy non-operational currencies and VES rows without a
                # historical rate remain readable in the original ledger, but
                # must not be silently interpreted as USD in converted reports.
                continue
            amount = self._to_currency(tx.amount_usd, tx.amount, tx.exchange_rate, rate)
            original = original_totals.setdefault(
                currency_name,
                {"income": Decimal("0"), "expenses": Decimal("0"), "savings": Decimal("0")},
            )
            key = (tx.date.year, tx.date.month)
            bucket = months.setdefault(
                key, {"income": Decimal("0"), "expenses": Decimal("0"), "savings": Decimal("0")}
            )
            day_bucket = days.setdefault(
                tx.date, {"income": Decimal("0"), "expenses": Decimal("0"), "savings": Decimal("0")}
            )
            if tx.type is TransactionType.INCOME:
                bucket["income"] += amount
                day_bucket["income"] += amount
                original["income"] += tx.amount
            elif tx.type is TransactionType.EXPENSE:
                bucket["expenses"] += amount
                day_bucket["expenses"] += amount
                original["expenses"] += tx.amount
                categories[str(tx.category_id or "uncategorised")] = (
                    categories.get(str(tx.category_id or "uncategorised"), Decimal("0")) + amount
                )
            elif tx.type is TransactionType.SAVINGS:
                bucket["savings"] += amount
                day_bucket["savings"] += amount
                original["savings"] += tx.amount
            elif tx.type is TransactionType.SAVINGS_WITHDRAWAL:
                bucket["savings"] -= amount
                day_bucket["savings"] -= amount
                original["savings"] -= tx.amount
            elif tx.type in (TransactionType.EXCHANGE_OUT, TransactionType.EXCHANGE_IN):
                exchange = exchange_totals.setdefault(
                    currency_name,
                    {"outgoing": Decimal("0"), "incoming": Decimal("0")},
                )
                exchange["outgoing" if tx.type is TransactionType.EXCHANGE_OUT else "incoming"] += (
                    tx.amount
                )

        month_items = [
            DateRangeReportMonth(
                year=year,
                month=month,
                income=values["income"],
                expenses=values["expenses"],
                savings=values["savings"],
                net=values["income"] - values["expenses"] - values["savings"],
            )
            for (year, month), values in sorted(months.items())
        ]
        total_income = sum((item.income for item in month_items), Decimal("0"))
        total_expenses = sum((item.expenses for item in month_items), Decimal("0"))
        total_savings = sum((item.savings for item in month_items), Decimal("0"))
        day_items = []
        current_day = query.start_date
        while current_day <= query.end_date:
            values = days.get(
                current_day,
                {"income": Decimal("0"), "expenses": Decimal("0"), "savings": Decimal("0")},
            )
            day_items.append(
                DateRangeReportDay(
                    date=current_day,
                    income=values["income"],
                    expenses=values["expenses"],
                    savings=values["savings"],
                    net=values["income"] - values["expenses"] - values["savings"],
                )
            )
            current_day += timedelta(days=1)
        return DateRangeReportResponse(
            start_date=query.start_date,
            end_date=query.end_date,
            currency=query.currency,
            total_income=total_income,
            total_expenses=total_expenses,
            total_savings=total_savings,
            net=total_income - total_expenses - total_savings,
            months=month_items,
            days=day_items,
            expenses_by_category=categories,
            original_currency_totals=original_totals,
            exchange_totals=exchange_totals,
            conversion_reference=conversion_reference,
            reference_rates=reference_rates,
            budget_totals=budget_totals,
            savings_goals=savings_goals,
            account_balances=account_balances,
        )

    def _account_balances(self, query, target_rate: Decimal) -> list[dict[str, str]]:
        if self._account_repo is None:
            return []
        bcv = self._rate_repo.get_latest(RateSource.BCV, "USD/VES")
        usd_to_ves = target_rate if query.currency is Currency.VES else (bcv.rate if bcv else None)
        result = []
        for account in self._account_repo.list_by_user(query.user_id):
            for currency, raw_amount in (account.current_balance or {}).items():
                amount = Decimal(str(raw_amount))
                if currency in (Currency.USD.value, Currency.USDT.value):
                    equivalent = amount * target_rate
                elif currency == Currency.VES.value:
                    equivalent = (amount / usd_to_ves) * target_rate if usd_to_ves else Decimal("0")
                else:
                    equivalent = Decimal("0")
                result.append(
                    {
                        "account_id": str(account.id),
                        "name": account.name,
                        "currency": currency,
                        "amount": str(amount),
                        "equivalent": str(equivalent),
                    }
                )
        return result

    def _savings_goals(self, query) -> list[dict[str, str]]:
        if self._goal_repo is None or self._deposit_repo is None:
            return []
        result = []
        for goal in self._goal_repo.list_by_user(query.user_id):
            contributed = sum(
                (
                    (
                        deposit.amount_usd
                        if deposit.amount_usd is not None
                        else (
                            deposit.amount
                            if deposit.currency in (Currency.USD, Currency.USDT)
                            else Decimal("0")
                        )
                    )
                    * (
                        Decimal("-1")
                        if getattr(deposit.entry_type, "value", deposit.entry_type) == "withdrawal"
                        else Decimal("1")
                    )
                    for deposit in self._deposit_repo.list_by_goal(goal.id)
                    if deposit.date <= query.end_date
                ),
                Decimal("0"),
            )
            result.append(
                {
                    "goal_id": str(goal.id),
                    "motive": goal.motive,
                    "target_usd": str(goal.target_amount_usd),
                    "contributed_usd": str(contributed),
                    "remaining_usd": str(max(goal.target_amount_usd - contributed, Decimal("0"))),
                }
            )
        return result

    def _budget_totals(self, query, transactions, target_rate: Decimal) -> list[dict[str, str]]:
        if self._budget_repo is None:
            return []
        result = []
        for plan in self._budget_repo.list_by_user(query.user_id):
            start, end = plan.period_bounds()
            if end < query.start_date or start > query.end_date:
                continue
            planned = sum(
                (item.planned_amount_usd for item in self._budget_repo.list_planned_items(plan.id)),
                Decimal("0"),
            )
            actual = sum(
                (
                    self._to_currency(tx.amount_usd, tx.amount, tx.exchange_rate, target_rate)
                    for tx in transactions
                    if tx.type is TransactionType.EXPENSE
                    and (tx.budget_plan_id is None or tx.budget_plan_id == plan.id)
                    and start <= tx.date <= end
                    and query.start_date <= tx.date <= query.end_date
                    and self._has_safe_conversion(
                        tx,
                        tx.currency.value if hasattr(tx.currency, "value") else str(tx.currency),
                    )
                ),
                Decimal("0"),
            )
            period = f"{start.isoformat()} to {end.isoformat()}"
            result.append(
                {
                    "plan_id": str(plan.id),
                    "period": period,
                    "planned_usd": str(planned),
                    "actual_usd": str(actual),
                    "residual_usd": str(planned - actual),
                }
            )
        return result

    def _target_rate(self, currency: Currency) -> tuple[Decimal, dict[str, str]]:
        if currency in (Currency.USD, Currency.USDT):
            return Decimal("1"), {"source": "fixed_parity", "pair": "USD/USDT", "rate": "1"}
        rate = self._rate_repo.get_latest(RateSource.BCV, "USD/VES")
        if rate is None or rate.rate is None or rate.rate <= 0:
            raise InvalidDateRangeError(
                "No hay una tasa BCV registrada para convertir el informe a VES."
            )
        return rate.rate, {"source": "BCV", "pair": "USD/VES", "rate": str(rate.rate)}

    @staticmethod
    def _to_currency(amount_usd, amount, exchange_rate, target_rate: Decimal) -> Decimal:
        usd = amount_usd if amount_usd is not None else amount / (exchange_rate or Decimal("1"))
        return usd * target_rate

    @staticmethod
    def _has_safe_conversion(tx, currency_name: str) -> bool:
        if tx.amount_usd is not None:
            return True
        if currency_name in {Currency.USD.value, Currency.USDT.value}:
            return True
        return (
            currency_name == Currency.VES.value
            and tx.exchange_rate is not None
            and tx.exchange_rate > 0
        )
