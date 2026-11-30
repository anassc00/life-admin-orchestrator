from collections.abc import Callable, Iterator
from contextlib import nullcontext

from application.dtos.finance import (
    ExpenseRegisteredResponse,
    RegisterExpenseCommand,
    UseSavingsForExpenseCommand,
    WithdrawFromSavingsCommand,
)
from application.use_cases.finance.register_expense import RegisterExpenseUseCase
from application.use_cases.finance.withdraw_from_savings import WithdrawFromSavingsUseCase
from domain.exceptions.finance import InvalidCurrencyExchangeError


class UseSavingsForExpenseUseCase:
    """Atomically release goal funds and register the corresponding expense."""

    def __init__(
        self,
        withdraw_use_case: WithdrawFromSavingsUseCase,
        expense_use_case: RegisterExpenseUseCase,
        atomic_context: Callable[[], "Iterator[None]"] | None = None,
    ) -> None:
        self._withdraw = withdraw_use_case
        self._expense = expense_use_case
        self._atomic = atomic_context if atomic_context is not None else nullcontext

    def execute(self, command: UseSavingsForExpenseCommand) -> ExpenseRegisteredResponse:
        if command.amount <= 0:
            raise ValueError("Expense amount must be positive.")

        with self._atomic():
            withdrawal = self._withdraw.execute(
                WithdrawFromSavingsCommand(
                    user_id=command.user_id,
                    goal_id=command.goal_id,
                    account_id=command.account_id,
                    amount=command.amount,
                    currency=command.currency,
                    date=command.date,
                    notes=command.notes or "Funds released for expense",
                )
            )
            if withdrawal.currency != command.currency or withdrawal.amount != command.amount:
                raise InvalidCurrencyExchangeError()
            return self._expense.execute(
                RegisterExpenseCommand(
                    user_id=command.user_id,
                    account_id=command.account_id,
                    category_name=command.category_name,
                    amount=command.amount,
                    currency=command.currency,
                    date=command.date,
                    description=command.description,
                    savings_entry_id=withdrawal.deposit_id,
                )
            )
