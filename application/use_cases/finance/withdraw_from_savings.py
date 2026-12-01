from collections.abc import Callable, Iterator
from contextlib import nullcontext
from decimal import Decimal

from application.dtos.finance import (
    NormalizeMoneyToUsdCommand,
    SavingsDepositCreatedResponse,
    WithdrawFromSavingsCommand,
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
    SavingsGoalInsufficientFundsError,
    SavingsGoalNotFoundError,
)
from domain.repositories.finance import (
    AccountRepository,
    SavingsDepositRepository,
    SavingsGoalRepository,
    TransactionRepository,
)


class WithdrawFromSavingsUseCase:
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
        self._atomic = atomic_context if atomic_context is not None else nullcontext
        self._money_normalizer = money_normalizer

    def execute(self, command: WithdrawFromSavingsCommand) -> SavingsDepositCreatedResponse:
        goal = self._goal_repo.get_by_id(command.goal_id)
        if goal is None:
            raise SavingsGoalNotFoundError(command.goal_id)
        if goal.user_id != command.user_id:
            raise AccountAccessForbiddenError()
        if command.amount <= 0:
            raise InvalidMoneyAmountError()
        if command.currency not in {Currency.VES, Currency.USD, Currency.USDT}:
            raise SavingsDepositCurrencyError()

        account = self._account_repo.get_by_id(command.account_id)
        if account is None:
            raise AccountNotFoundError(command.account_id)
        if account.user_id != command.user_id:
            raise AccountAccessForbiddenError()
        if command.currency not in account.supported_currencies:
            raise SavingsDepositCurrencyError()

        conversion = (
            self._money_normalizer.execute(
                NormalizeMoneyToUsdCommand(amount=command.amount, currency=command.currency)
            )
            if self._money_normalizer
            else None
        )
        amount_usd = conversion.amount_usd if conversion else command.amount
        current_usd = sum(
            (
                (
                    entry.amount_usd
                    if entry.amount_usd is not None
                    else entry.amount
                    if entry.currency in ("USD", "USDT")
                    else Decimal("0")
                )
                * (-1 if entry.entry_type is SavingsEntryType.WITHDRAWAL else 1)
                for entry in self._deposit_repo.list_by_goal(goal.id)
            ),
            Decimal("0"),
        )
        if amount_usd > current_usd:
            raise SavingsGoalInsufficientFundsError()

        entry = SavingsDeposit(
            user_id=command.user_id,
            goal_id=command.goal_id,
            account_id=command.account_id,
            amount=command.amount,
            currency=command.currency,
            date=command.date,
            notes=command.notes,
            entry_type=SavingsEntryType.WITHDRAWAL,
            amount_usd=conversion.amount_usd if conversion else None,
            conversion_source=conversion.source if conversion else None,
            conversion_observed_at=conversion.observed_at if conversion else None,
        )
        tx = Transaction(
            user_id=command.user_id,
            account_id=command.account_id,
            type=TransactionType.SAVINGS_WITHDRAWAL,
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
            notes=command.notes or f"Retiro de ahorro: {goal.motive}",
            savings_entry_id=entry.id,
        )
        with self._atomic():
            self._deposit_repo.save(entry)
            self._tx_repo.save(tx)

        return SavingsDepositCreatedResponse(
            deposit_id=entry.id,
            goal_id=entry.goal_id,
            amount=entry.amount,
            currency=entry.currency,
            entry_type=entry.entry_type,
        )
