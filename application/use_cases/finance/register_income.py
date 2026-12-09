from decimal import Decimal

from application.dtos.finance import (
    IncomeRegisteredResponse,
    NormalizeMoneyToUsdCommand,
    RegisterIncomeCommand,
)
from application.use_cases.finance.normalize_money_to_usd import NormalizeMoneyToUsdUseCase
from domain.entities.finance import Transaction, TransactionType
from domain.exceptions.finance import (
    AccountAccessForbiddenError,
    AccountNotFoundError,
    BudgetPlanAccessForbiddenError,
    BudgetPlanNotFoundError,
)
from domain.repositories.finance import (
    AccountRepository,
    BudgetPlanRepository,
    TransactionRepository,
)


class RegisterIncomeUseCase:
    def __init__(
        self,
        account_repo: AccountRepository,
        transaction_repo: TransactionRepository,
        money_normalizer: NormalizeMoneyToUsdUseCase | None = None,
        budget_plan_repo: BudgetPlanRepository | None = None,
    ) -> None:
        self._account_repo = account_repo
        self._transaction_repo = transaction_repo
        self._money_normalizer = money_normalizer
        self._budget_plan_repo = budget_plan_repo

    def execute(self, command: RegisterIncomeCommand) -> IncomeRegisteredResponse:
        account = self._account_repo.get_by_id(command.account_id)
        if account is None:
            raise AccountNotFoundError(command.account_id)

        if account.user_id != command.user_id:
            raise AccountAccessForbiddenError()

        if command.budget_plan_id is not None and self._budget_plan_repo is not None:
            plan = self._budget_plan_repo.get_by_id(command.budget_plan_id)
            if plan is None:
                raise BudgetPlanNotFoundError()
            if plan.user_id != command.user_id:
                raise BudgetPlanAccessForbiddenError()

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
            type=TransactionType.INCOME,
            amount=command.amount,
            currency=command.currency,
            # Keep the legacy field populated with the observed quote for
            # compatibility; the immutable USD snapshot is the source of truth.
            exchange_rate=(
                (Decimal("1") / conversion.rate_to_usd)
                if conversion and conversion.rate_to_usd
                else command.exchange_rate
            ),
            category=command.category,
            is_base_salary=command.is_base_salary,
            date=command.date,
            notes=command.notes,
            budget_plan_id=command.budget_plan_id,
            amount_usd=conversion.amount_usd if conversion else None,
            conversion_source=conversion.source if conversion else None,
            conversion_observed_at=conversion.observed_at if conversion else None,
        )
        self._transaction_repo.save(tx)

        return IncomeRegisteredResponse(
            transaction_id=tx.id,
            type=tx.type,
            amount=tx.amount,
            currency=tx.currency,
            is_base_salary=tx.is_base_salary,
            notes=tx.notes,
        )
