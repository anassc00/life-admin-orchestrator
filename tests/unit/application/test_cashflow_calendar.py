from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from application.use_cases.finance.get_cashflow_calendar import GetCashflowCalendarUseCase
from domain.entities.finance import TransactionType


def test_cashflow_prefers_persisted_usd_conversion_snapshot() -> None:
    repository = MagicMock()
    repository.list_by_user.return_value = [
        SimpleNamespace(
            date=date(2026, 5, 4),
            type=TransactionType.INCOME,
            amount=Decimal("100"),
            exchange_rate=Decimal("2"),
            amount_usd=Decimal("40"),
        ),
        SimpleNamespace(
            date=date(2026, 5, 4),
            type=TransactionType.EXPENSE,
            amount=Decimal("30"),
            exchange_rate=Decimal("3"),
            amount_usd=None,
        ),
    ]

    result = GetCashflowCalendarUseCase(repository).execute(uuid4(), 2026, 5)

    day = result.days[3]
    assert day.income_usd == Decimal("40.00")
    assert day.expenses_usd == Decimal("10.00")
    assert day.balance_usd == Decimal("30.00")
