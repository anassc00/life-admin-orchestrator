from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

from application.dtos.finance import RegisterExpenseCommand
from application.use_cases.finance.register_expense import RegisterExpenseUseCase
from domain.entities.finance import (
    Account,
    AccountType,
    BudgetPeriodType,
    BudgetPlan,
    Currency,
    ExpenseCategory,
)


def test_expense_automatically_links_to_most_specific_budget_period() -> None:
    user_id = uuid4()
    account = Account(
        user_id=user_id,
        name="wallet",
        type=AccountType.CASH,
        supported_currencies=[Currency.USD],
        default_currencies=[Currency.USD],
    )
    category = ExpenseCategory(user_id=user_id, name="Food")
    monthly = BudgetPlan(user_id=user_id, year=2026, month=11, budget_usd=Decimal("500"))
    biweekly = BudgetPlan(
        user_id=user_id,
        year=2026,
        month=11,
        budget_usd=Decimal("250"),
        period_type=BudgetPeriodType.BIWEEKLY,
        biweekly_period=2,
    )
    account_repo = MagicMock()
    account_repo.get_by_id.return_value = account
    category_repo = MagicMock()
    category_repo.get_by_name.return_value = category
    budget_repo = MagicMock()
    budget_repo.list_by_user.return_value = [monthly, biweekly]
    budget_repo.get_by_id.side_effect = {monthly.id: monthly, biweekly.id: biweekly}.get
    tx_repo = MagicMock()

    RegisterExpenseUseCase(
        account_repo, category_repo, tx_repo, budget_plan_repo=budget_repo
    ).execute(
        RegisterExpenseCommand(
            user_id=user_id,
            account_id=account.id,
            category_name="Food",
            amount=Decimal("25"),
            currency=Currency.USD,
            date=date(2026, 11, 20),
        )
    )

    saved = tx_repo.save.call_args[0][0]
    assert saved.budget_plan_id == biweekly.id


def test_expense_from_selected_budget_can_use_date_outside_budget_period() -> None:
    user_id = uuid4()
    account = Account(
        user_id=user_id,
        name="wallet",
        type=AccountType.CASH,
        supported_currencies=[Currency.USD],
        default_currencies=[Currency.USD],
    )
    category = ExpenseCategory(user_id=user_id, name="Food")
    budget = BudgetPlan(
        user_id=user_id,
        year=2026,
        month=11,
        budget_usd=Decimal("250"),
        period_type=BudgetPeriodType.BIWEEKLY,
        biweekly_period=2,
    )
    account_repo = MagicMock()
    account_repo.get_by_id.return_value = account
    category_repo = MagicMock()
    category_repo.get_by_name.return_value = category
    budget_repo = MagicMock()
    budget_repo.get_by_id.return_value = budget
    tx_repo = MagicMock()

    RegisterExpenseUseCase(
        account_repo, category_repo, tx_repo, budget_plan_repo=budget_repo
    ).execute(
        RegisterExpenseCommand(
            user_id=user_id,
            account_id=account.id,
            category_name="Food",
            amount=Decimal("25"),
            currency=Currency.USD,
            date=date(2026, 12, 1),
            budget_plan_id=budget.id,
        )
    )

    saved = tx_repo.save.call_args[0][0]
    assert saved.budget_plan_id == budget.id
    assert saved.date == date(2026, 12, 1)
