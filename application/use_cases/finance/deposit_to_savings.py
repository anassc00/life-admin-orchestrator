from collections.abc import Callable, Iterator
from contextlib import nullcontext
from decimal import Decimal

from application.dtos.finance import (
    DepositToSavingsCommand,
    NormalizeMoneyToUsdCommand,
    SavingsDepositCreatedResponse,
)
from application.use_cases.finance.normalize_money_to_usd import NormalizeMoneyToUsdUseCase
from domain.entities.finance import (
    Currency,
    SavingsDeposit,
    SavingsEntryType,
    Transaction,
    TransactionType,
)
from domain.exceptions.finance import (
    AccountAccessForbiddenError,
    AccountNotFoundError,
    InvalidMoneyAmountError,
    SavingsDepositCurrencyError,
    SavingsGoalNotFoundError,
)
from domain.repositories.finance import (
    AccountRepository,
    SavingsDepositRepository,
    SavingsGoalRepository,
    TransactionRepository,
)

_ALLOWED_CURRENCIES = {Currency.VES, Currency.USD, Currency.USDT}


class DepositToSavingsUseCase:
    def __init__(
        self,
        savings_goal_repo: SavingsGoalRepository,
        savings_deposit_repo: SavingsDepositRepository,
        transaction_repo: TransactionRepository,
        account_repo: AccountRepository,
        atomic_context: Callable[[], "Iterator[None]"] | None = None,
        money_normalizer: NormalizeMoneyToUsdUseCase | None = None,
    ) -> None:
        self._goal_repo = savings_goal_repo
        self._deposit_repo = savings_deposit_repo
        self._tx_repo = transaction_repo
        self._account_repo = account_repo
        self._money_normalizer = money_normalizer
        # Allow injection of an atomic context (e.g. django.db.transaction.atomic).
        # Falls back to nullcontext so tests and non-Django callers work without changes.
        self._atomic = atomic_context if atomic_context is not None else nullcontext

    def execute(self, command: DepositToSavingsCommand) -> SavingsDepositCreatedResponse:
        # Verify the goal exists
        goal = self._goal_repo.get_by_id(command.goal_id)
        if goal is None:
            raise SavingsGoalNotFoundError(command.goal_id)

        if command.amount <= 0:
            raise InvalidMoneyAmountError()
        if command.currency not in _ALLOWED_CURRENCIES:
            raise SavingsDepositCurrencyError()

        account = self._account_repo.get_by_id(command.account_id)
        if account is None:
            raise AccountNotFoundError(command.account_id)
        if account.user_id != command.user_id:
            raise AccountAccessForbiddenError()
        if command.currency not in account.supported_currencies:
            raise SavingsDepositCurrencyError()
        if (
            isinstance(account.current_balance, dict)
            and command.currency.value in account.current_balance
        ):
            available = Decimal(account.current_balance.get(command.currency.value, "0"))
            if available < command.amount:
                raise InvalidMoneyAmountError()

        conversion = (
            self._money_normalizer.execute(
                NormalizeMoneyToUsdCommand(amount=command.amount, currency=command.currency)
            )
            if self._money_normalizer
            else None
        )

        deposit = SavingsDeposit(
            user_id=command.user_id,
            goal_id=command.goal_id,
            account_id=command.account_id,
            amount=command.amount,
            currency=command.currency,
            date=command.date,
            notes=command.notes,
            amount_usd=conversion.amount_usd if conversion else None,
            conversion_source=conversion.source if conversion else None,
            conversion_observed_at=conversion.observed_at if conversion else None,
        )
        tx = Transaction(
            user_id=command.user_id,
            account_id=command.account_id,
            type=TransactionType.SAVINGS,
            amount=command.amount,
            currency=command.currency,
            exchange_rate=(
                Decimal("1") / conversion.rate_to_usd
                if conversion and conversion.rate_to_usd
                else Decimal("1")
            ),
            amount_usd=conversion.amount_usd if conversion else None,
            conversion_source=conversion.source if conversion else None,
            conversion_observed_at=conversion.observed_at if conversion else None,
            date=command.date,
            notes=f"Aporte a ahorro: {goal.motive}",
            savings_entry_id=deposit.id,
            budget_plan_id=command.budget_plan_id,
            planned_item_id=command.planned_item_id,
        )

        # Both writes happen atomically — if either fails, neither is committed.
        with self._atomic():
            self._deposit_repo.save(deposit)
            self._tx_repo.save(tx)

            # Auto-complete the goal when total USD deposits reach the target
            if not goal.is_completed:
                all_deposits = self._deposit_repo.list_by_goal(goal.id)
                total_usd = sum(
                    (
                        (
                            d.amount_usd
                            if d.amount_usd is not None
                            else d.amount
                            if d.currency in (Currency.USD, Currency.USDT)
                            else Decimal("0")
                        )
                        * (-1 if d.entry_type is SavingsEntryType.WITHDRAWAL else 1)
                        for d in all_deposits
                    ),
                    Decimal("0"),
                )
                if total_usd >= goal.target_amount_usd:
                    completed_goal = goal.model_copy(update={"is_completed": True})
                    self._goal_repo.save(completed_goal)

        return SavingsDepositCreatedResponse(
            deposit_id=deposit.id,
            goal_id=deposit.goal_id,
            amount=deposit.amount,
            currency=deposit.currency,
            entry_type=deposit.entry_type,
        )
