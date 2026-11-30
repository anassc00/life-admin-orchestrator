from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

from application.dtos.finance import ReverseTransactionCommand
from application.use_cases.finance.reverse_transaction import ReverseTransactionUseCase
from domain.entities.finance import Currency, Transaction, TransactionType


def test_reversing_an_exchange_creates_a_compensating_pair() -> None:
    user_id = uuid4()
    out_id = uuid4()
    in_id = uuid4()
    out = Transaction(
        id=out_id,
        user_id=user_id,
        account_id=uuid4(),
        type=TransactionType.EXCHANGE_OUT,
        amount=Decimal("100"),
        currency=Currency.USD,
        exchange_rate=Decimal("36"),
        date=date(2026, 5, 1),
        related_transaction_id=in_id,
    )
    incoming = Transaction(
        id=in_id,
        user_id=user_id,
        account_id=uuid4(),
        type=TransactionType.EXCHANGE_IN,
        amount=Decimal("3600"),
        currency=Currency.VES,
        exchange_rate=Decimal("0.0277777778"),
        date=date(2026, 5, 1),
        related_transaction_id=out_id,
    )
    tx_repo = MagicMock()
    tx_repo.get_by_id.side_effect = [out, incoming]
    user_repo = MagicMock()
    user_repo.get_by_id.return_value = MagicMock(hashed_password="hashed")
    password_hasher = MagicMock()
    password_hasher.verify.return_value = True

    result = ReverseTransactionUseCase(tx_repo, user_repo, password_hasher).execute(
        ReverseTransactionCommand(user_id=user_id, transaction_id=out_id, password="secret")
    )

    tx_repo.save_exchange_pair.assert_called_once()
    first, second = tx_repo.save_exchange_pair.call_args.args
    assert {first.type, second.type} == {TransactionType.EXCHANGE_IN, TransactionType.EXCHANGE_OUT}
    assert first.related_transaction_id == second.id
    assert second.related_transaction_id == first.id
    assert result.related_reversal_transaction_id in {first.id, second.id}
