from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

from application.dtos.finance import (
    CurrencyExchangeRegisteredResponse,
    RegisterCurrencyExchangeCommand,
)
from domain.entities.finance import Transaction, TransactionType
from domain.exceptions.finance import (
    AccountAccessForbiddenError,
    AccountNotFoundError,
    InsufficientAccountFundsError,
    InvalidCurrencyExchangeError,
)
from domain.repositories.finance import AccountRepository, TransactionRepository


class RegisterCurrencyExchangeUseCase:
    def __init__(
        self,
        account_repo: AccountRepository,
        transaction_repo: TransactionRepository,
    ) -> None:
        self._account_repo = account_repo
        self._transaction_repo = transaction_repo

    def _round4(self, value: Decimal) -> Decimal:
        """Round a Decimal to 4 decimal places."""
        return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def execute(
        self, command: RegisterCurrencyExchangeCommand
    ) -> CurrencyExchangeRegisteredResponse:
        source = self._account_repo.get_by_id(command.source_account_id)
        if source is None:
            raise AccountNotFoundError(command.source_account_id)

        if source.user_id != command.user_id:
            raise AccountAccessForbiddenError()

        dest = self._account_repo.get_by_id(command.dest_account_id)
        if dest is None:
            raise AccountNotFoundError(command.dest_account_id)

        if dest.user_id != command.user_id:
            raise AccountAccessForbiddenError()

        if (
            command.currency_out == command.currency_in
            or command.amount_out <= 0
            or command.amount_in <= 0
            or (
                isinstance(source.supported_currencies, list)
                and command.currency_out not in source.supported_currencies
            )
            or (
                isinstance(dest.supported_currencies, list)
                and command.currency_in not in dest.supported_currencies
            )
        ):
            raise InvalidCurrencyExchangeError()

        if isinstance(source.current_balance, dict):
            available = Decimal(source.current_balance.get(command.currency_out.value, "0"))
            if available < command.amount_out:
                raise InsufficientAccountFundsError(command.currency_out.value)

        # Round all amounts to 4 decimal places before persistence.
        amount_out = self._round4(command.amount_out)
        amount_in = self._round4(command.amount_in)
        exchange_rate = self._round4(amount_in / amount_out)

        out_id = uuid4()
        in_id = uuid4()

        tx_out = Transaction(
            id=out_id,
            user_id=command.user_id,
            account_id=command.source_account_id,
            type=TransactionType.EXCHANGE_OUT,
            amount=amount_out,
            currency=command.currency_out,
            exchange_rate=exchange_rate,
            date=command.date,
            notes=command.notes,
            related_transaction_id=in_id,
        )
        tx_in = Transaction(
            id=in_id,
            user_id=command.user_id,
            account_id=command.dest_account_id,
            type=TransactionType.EXCHANGE_IN,
            amount=amount_in,
            currency=command.currency_in,
            exchange_rate=Decimal("1") / exchange_rate if exchange_rate > 0 else Decimal("0"),
            date=command.date,
            notes=command.notes,
            related_transaction_id=out_id,
        )

        self._transaction_repo.save_exchange_pair(tx_out, tx_in)

        return CurrencyExchangeRegisteredResponse(
            tx_out_id=out_id,
            tx_in_id=in_id,
            amount_out=amount_out,
            currency_out=command.currency_out,
            amount_in=amount_in,
            currency_in=command.currency_in,
            exchange_rate=exchange_rate,
        )
