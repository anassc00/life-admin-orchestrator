from decimal import Decimal

from application.dtos.finance import (
    ExpenseRegisteredResponse,
    NormalizeMoneyToUsdCommand,
    RegisterExpenseCommand,
)
from application.use_cases.finance.normalize_money_to_usd import NormalizeMoneyToUsdUseCase
from domain.entities.finance import BudgetPeriodType, Transaction, TransactionType
from domain.exceptions.finance import (
    AccountAccessForbiddenError,
    AccountNotFoundError,
    BudgetPlanDateMismatchError,
    BudgetPlanNotFoundError,
    ExpenseCategoryNotFoundError,
)
from domain.repositories.finance import (
    AccountRepository,
    BudgetPlanRepository,
    ExpenseCategoryRepository,
    TransactionRepository,
)


class RegisterExpenseUseCase:
    def __init__(
        self,
        account_repo: AccountRepository,
        category_repo: ExpenseCategoryRepository,
        transaction_repo: TransactionRepository,
        money_normalizer: NormalizeMoneyToUsdUseCase | None = None,
        budget_plan_repo: BudgetPlanRepository | None = None,
    ) -> None:
        self._account_repo = account_repo
        self._category_repo = category_repo
        self._transaction_repo = transaction_repo
        self._money_normalizer = money_normalizer
        self._budget_plan_repo = budget_plan_repo

    def execute(self, command: RegisterExpenseCommand) -> ExpenseRegisteredResponse:
        account = self._account_repo.get_by_id(command.account_id)
        if account is None:
            raise AccountNotFoundError(command.account_id)

        if account.user_id != command.user_id:
            raise AccountAccessForbiddenError()

        category = (
            self._category_repo.get_by_id(command.category_id)
            if command.category_id is not None
            else self._category_repo.get_by_name(command.user_id, command.category_name)
        )
        if category is not None and category.user_id != command.user_id:
            raise AccountAccessForbiddenError()
        if category is None:
            raise ExpenseCategoryNotFoundError(category_name=command.category_name)

        selected_plan_id = command.budget_plan_id
        if self._budget_plan_repo is not None and selected_plan_id is None:
            matching_plans = [
                plan
                for plan in self._budget_plan_repo.list_by_user(command.user_id)
                if plan.includes_date(command.date)
            ]
            # A biweekly plan is more specific than a monthly plan when both
            # cover the date; this keeps the UI flow automatic and predictable.
            matching_plans.sort(
                key=lambda plan: plan.period_type is BudgetPeriodType.MONTHLY
            )
            selected_plan_id = matching_plans[0].id if matching_plans else None

        if selected_plan_id is not None and self._budget_plan_repo is not None:
            plan = self._budget_plan_repo.get_by_id(selected_plan_id)
            if plan is None:
                raise BudgetPlanNotFoundError()
            if plan.user_id != command.user_id:
                raise AccountAccessForbiddenError()
            if not plan.includes_date(command.date):
                raise BudgetPlanDateMismatchError()

        conversion = (
            self._money_normalizer.execute(
                NormalizeMoneyToUsdCommand(amount=command.amount, currency=command.currency)
            )
            if self._money_normalizer
            else None
        )
        tx = Transaction(
            user_id=command.user_id,
            account_id=command.account_id,
            type=TransactionType.EXPENSE,
            amount=command.amount,
            currency=command.currency,
            exchange_rate=(
                (Decimal("1") / conversion.rate_to_usd)
                if conversion and conversion.rate_to_usd
                else command.exchange_rate
            ),
            category_id=category.id,
            description=command.description,
            date=command.date,
            amount_usd=conversion.amount_usd if conversion else None,
            conversion_source=conversion.source if conversion else None,
            conversion_observed_at=conversion.observed_at if conversion else None,
            budget_plan_id=selected_plan_id,
            savings_entry_id=command.savings_entry_id,
        )
        self._transaction_repo.save(tx)

        return ExpenseRegisteredResponse(
            transaction_id=tx.id,
            amount=tx.amount,
            currency=tx.currency,
            category_id=tx.category_id,  # type: ignore[arg-type]
            description=tx.description,
        )
