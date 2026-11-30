from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

from application.dtos.finance import ExpenseRegisteredResponse, UseSavingsForExpenseCommand
from application.use_cases.finance.use_savings_for_expense import UseSavingsForExpenseUseCase
from domain.entities.finance import Currency


def test_use_savings_for_expense_links_withdrawal_to_expense() -> None:
    withdraw = MagicMock()
    withdraw.execute.return_value = MagicMock(
        deposit_id=uuid4(), amount=Decimal("75"), currency=Currency.USD
    )
    expense = MagicMock()
    expense.execute.return_value = ExpenseRegisteredResponse(
        transaction_id=uuid4(),
        amount=Decimal("75"),
        currency=Currency.USD,
        category_id=uuid4(),
        description="Chair",
    )
    result = UseSavingsForExpenseUseCase(withdraw, expense).execute(
        UseSavingsForExpenseCommand(
            user_id=uuid4(),
            goal_id=uuid4(),
            account_id=uuid4(),
            category_name="Compras",
            amount=Decimal("75"),
            currency=Currency.USD,
            date=date(2026, 11, 28),
            description="Chair",
        )
    )
    assert result.amount == Decimal("75")
    command = expense.execute.call_args[0][0]
    assert command.savings_entry_id == withdraw.execute.return_value.deposit_id
