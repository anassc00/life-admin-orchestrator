from application.clock import local_date
from application.dtos.finance import ReverseTransactionCommand, TransactionReversedResponse
from domain.entities.finance import Transaction, TransactionType
from domain.exceptions.finance import (
    ExchangePairIntegrityError,
    InvalidEditionCredentialsError,
    TransactionNotFoundError,
    TransactionReversalNotSupportedError,
    UnauthorizedEditError,
)
from domain.repositories.finance import TransactionRepository
from domain.repositories.user import PasswordHasher, UserRepository

_REVERSIBLE_TYPES = {
    TransactionType.INCOME,
    TransactionType.EXPENSE,
    TransactionType.EXCHANGE_IN,
    TransactionType.EXCHANGE_OUT,
}
_REVERSAL_MAP = {
    TransactionType.INCOME: TransactionType.EXPENSE,
    TransactionType.EXPENSE: TransactionType.INCOME,
}


class ReverseTransactionUseCase:
    def __init__(
        self,
        transaction_repo: TransactionRepository,
        user_repo: UserRepository,
        password_hasher: PasswordHasher,
    ) -> None:
        self._transaction_repo = transaction_repo
        self._user_repo = user_repo
        self._password_hasher = password_hasher

    def execute(self, command: ReverseTransactionCommand) -> TransactionReversedResponse:
        tx = self._transaction_repo.get_by_id(command.transaction_id)
        if tx is None:
            raise TransactionNotFoundError(command.transaction_id)

        if tx.user_id != command.user_id:
            raise UnauthorizedEditError()

        user = self._user_repo.get_by_id(command.user_id)
        if user is None or not self._password_hasher.verify(command.password, user.hashed_password):
            raise InvalidEditionCredentialsError()

        if tx.type not in _REVERSIBLE_TYPES:
            raise TransactionReversalNotSupportedError()

        if tx.type in {TransactionType.EXCHANGE_IN, TransactionType.EXCHANGE_OUT}:
            if tx.related_transaction_id is None:
                raise ExchangePairIntegrityError()
            related = self._transaction_repo.get_by_id(tx.related_transaction_id)
            if (
                related is None
                or related.related_transaction_id != tx.id
                or related.user_id != tx.user_id
                or related.type == tx.type
            ):
                raise ExchangePairIntegrityError()

            from uuid import uuid4

            selected_id = uuid4()
            related_id = uuid4()
            selected_type = (
                TransactionType.EXCHANGE_IN
                if tx.type is TransactionType.EXCHANGE_OUT
                else TransactionType.EXCHANGE_OUT
            )
            related_type = (
                TransactionType.EXCHANGE_IN
                if related.type is TransactionType.EXCHANGE_OUT
                else TransactionType.EXCHANGE_OUT
            )
            reversal_date = local_date()
            selected_reversal = Transaction(
                id=selected_id,
                user_id=tx.user_id,
                account_id=tx.account_id,
                type=selected_type,
                amount=tx.amount,
                currency=tx.currency,
                exchange_rate=related.exchange_rate,
                date=reversal_date,
                notes=f"Reversal of exchange {tx.id}",
                related_transaction_id=related_id,
            )
            related_reversal = Transaction(
                id=related_id,
                user_id=related.user_id,
                account_id=related.account_id,
                type=related_type,
                amount=related.amount,
                currency=related.currency,
                exchange_rate=tx.exchange_rate,
                date=reversal_date,
                notes=f"Reversal of exchange {related.id}",
                related_transaction_id=selected_id,
            )
            self._transaction_repo.save_exchange_pair(
                selected_reversal
                if selected_type is TransactionType.EXCHANGE_OUT
                else related_reversal,
                related_reversal
                if selected_type is TransactionType.EXCHANGE_OUT
                else selected_reversal,
            )
            return TransactionReversedResponse(
                original_transaction_id=tx.id,
                reversal_transaction_id=selected_reversal.id,
                related_reversal_transaction_id=related_reversal.id,
                amount=selected_reversal.amount,
                currency=selected_reversal.currency,
                date=reversal_date,
            )

        reversal = Transaction(
            user_id=tx.user_id,
            account_id=tx.account_id,
            type=_REVERSAL_MAP[tx.type],
            amount=tx.amount,
            currency=tx.currency,
            exchange_rate=tx.exchange_rate,
            category=tx.category,
            category_id=tx.category_id,
            description=f"Reversal of {tx.id}",
            date=local_date(),
            notes=f"Reversal of transaction {tx.id}",
        )
        self._transaction_repo.save(reversal)

        return TransactionReversedResponse(
            original_transaction_id=tx.id,
            reversal_transaction_id=reversal.id,
            amount=reversal.amount,
            currency=reversal.currency,
            date=reversal.date,
        )
