from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.dtos.finance import RegisterCurrencyExchangeCommand
from application.use_cases.finance.register_currency_exchange import RegisterCurrencyExchangeUseCase
from domain.entities.finance import Account, AccountType, Currency
from domain.exceptions.finance import InsufficientAccountFundsError


def test_exchange_rate_is_computed_from_amounts_and_source_balance_is_required() -> None:
    user_id = uuid4()
    source_id, destination_id = uuid4(), uuid4()
    source = Account(
        id=source_id,
        user_id=user_id,
        name="USD account",
        type=AccountType.BANK,
        supported_currencies=[Currency.USD],
        default_currencies=[Currency.USD],
        current_balance={Currency.USD.value: "100"},
    )
    destination = Account(
        id=destination_id,
        user_id=user_id,
        name="VES account",
        type=AccountType.BANK,
        supported_currencies=[Currency.VES],
        default_currencies=[Currency.VES],
    )
    accounts = {source_id: source, destination_id: destination}
    account_repo = MagicMock()
    account_repo.get_by_id.side_effect = accounts.get
    tx_repo = MagicMock()

    result = RegisterCurrencyExchangeUseCase(account_repo, tx_repo).execute(
        RegisterCurrencyExchangeCommand(
            user_id=user_id,
            source_account_id=source_id,
            dest_account_id=destination_id,
            amount_out=Decimal("25"),
            currency_out=Currency.USD,
            amount_in=Decimal("900"),
            currency_in=Currency.VES,
            date=date(2026, 11, 28),
        )
    )

    assert result.exchange_rate == Decimal("36.0000")
    assert tx_repo.save_exchange_pair.call_args[0][0].exchange_rate == Decimal("36.0000")

    with pytest.raises(InsufficientAccountFundsError):
        RegisterCurrencyExchangeUseCase(account_repo, tx_repo).execute(
            RegisterCurrencyExchangeCommand(
                user_id=user_id,
                source_account_id=source_id,
                dest_account_id=destination_id,
                amount_out=Decimal("101"),
                currency_out=Currency.USD,
                amount_in=Decimal("3636"),
                currency_in=Currency.VES,
                date=date(2026, 11, 28),
            )
        )
