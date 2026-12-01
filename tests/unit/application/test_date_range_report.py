from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.dtos.finance import DateRangeReportQuery
from application.use_cases.finance.generate_date_range_report import GenerateDateRangeReportUseCase
from domain.entities.finance import (
    BudgetPlan,
    Currency,
    PlannedItem,
    SavingsDeposit,
    SavingsEntryType,
    SavingsGoal,
    Transaction,
    TransactionType,
)
from domain.exceptions.finance import InvalidDateRangeError


def test_date_range_report_defaults_to_usd_and_groups_transactions() -> None:
    user_id = uuid4()
    tx_repo = MagicMock()
    tx_repo.list_by_user.return_value = [
        Transaction(
            user_id=user_id,
            account_id=uuid4(),
            type=TransactionType.INCOME,
            amount=Decimal("100"),
            currency=Currency.USD,
            exchange_rate=Decimal("1"),
            date=date(2026, 11, 1),
            amount_usd=Decimal("100"),
        ),
        Transaction(
            user_id=user_id,
            account_id=uuid4(),
            type=TransactionType.EXPENSE,
            amount=Decimal("25"),
            currency=Currency.USD,
            exchange_rate=Decimal("1"),
            date=date(2026, 11, 2),
            amount_usd=Decimal("25"),
        ),
    ]
    result = GenerateDateRangeReportUseCase(tx_repo, MagicMock()).execute(
        DateRangeReportQuery(
            user_id=user_id,
            start_date=date(2026, 11, 1),
            end_date=date(2026, 11, 30),
        )
    )
    assert result.total_income == Decimal("100")
    assert result.total_expenses == Decimal("25")
    assert result.net == Decimal("75")
    assert result.conversion_reference["source"] == "fixed_parity"
    assert len(result.days) == 30
    assert [item.date.isoformat() for item in result.days[:2]] == ["2026-11-01", "2026-11-02"]
    assert result.days[0].income == Decimal("100")
    assert result.days[1].expenses == Decimal("25")
    assert result.days[2].net == Decimal("0")


def test_date_range_report_rejects_more_than_one_year() -> None:
    with pytest.raises(InvalidDateRangeError):
        GenerateDateRangeReportUseCase(MagicMock(), MagicMock()).execute(
            DateRangeReportQuery(
                user_id=uuid4(),
                start_date=date(2025, 1, 1),
                end_date=date(2026, 1, 3),
            )
        )


def test_date_range_report_keeps_exchange_movements_separate() -> None:
    user_id = uuid4()
    tx_repo = MagicMock()
    tx_repo.list_by_user.return_value = [
        Transaction(
            user_id=user_id,
            account_id=uuid4(),
            type=TransactionType.EXCHANGE_OUT,
            amount=Decimal("100"),
            currency=Currency.USD,
            exchange_rate=Decimal("1"),
            date=date(2026, 11, 5),
        ),
        Transaction(
            user_id=user_id,
            account_id=uuid4(),
            type=TransactionType.EXCHANGE_IN,
            amount=Decimal("36000"),
            currency=Currency.VES,
            exchange_rate=Decimal("360"),
            date=date(2026, 11, 5),
        ),
    ]
    result = GenerateDateRangeReportUseCase(tx_repo, MagicMock()).execute(
        DateRangeReportQuery(
            user_id=user_id, start_date=date(2026, 11, 1), end_date=date(2026, 11, 30)
        )
    )
    assert result.total_income == Decimal("0")
    assert result.exchange_totals["USD"]["outgoing"] == Decimal("100")
    assert result.exchange_totals["VES"]["incoming"] == Decimal("36000")


def test_date_range_report_excludes_unmapped_ves_from_converted_totals() -> None:
    user_id = uuid4()
    tx_repo = MagicMock()
    tx_repo.list_by_user.return_value = [
        Transaction(
            user_id=user_id,
            account_id=uuid4(),
            type=TransactionType.EXPENSE,
            amount=Decimal("500"),
            currency=Currency.VES,
            exchange_rate=Decimal("0"),
            date=date(2026, 11, 5),
            amount_usd=None,
        )
    ]

    result = GenerateDateRangeReportUseCase(tx_repo, MagicMock()).execute(
        DateRangeReportQuery(
            user_id=user_id,
            start_date=date(2026, 11, 1),
            end_date=date(2026, 11, 30),
        )
    )

    assert result.total_expenses == Decimal("0")
    assert result.original_currency_totals == {}


def test_date_range_report_goal_balance_includes_history_before_range() -> None:
    user_id = uuid4()
    goal = SavingsGoal(user_id=user_id, motive="Desk", target_amount_usd=Decimal("500"))
    prior = SavingsDeposit(
        user_id=user_id,
        goal_id=goal.id,
        account_id=uuid4(),
        amount=Decimal("200"),
        currency=Currency.USD,
        date=date(2026, 1, 15),
        amount_usd=Decimal("200"),
    )
    current = SavingsDeposit(
        user_id=user_id,
        goal_id=goal.id,
        account_id=uuid4(),
        amount=Decimal("50"),
        currency=Currency.USD,
        date=date(2026, 11, 10),
        amount_usd=Decimal("50"),
        entry_type=SavingsEntryType.WITHDRAWAL,
    )
    goal_repo = MagicMock()
    goal_repo.list_by_user.return_value = [goal]
    deposit_repo = MagicMock()
    deposit_repo.list_by_goal.return_value = [prior, current]
    result = GenerateDateRangeReportUseCase(
        MagicMock(), MagicMock(), goal_repo=goal_repo, deposit_repo=deposit_repo
    ).execute(
        DateRangeReportQuery(
            user_id=user_id, start_date=date(2026, 11, 1), end_date=date(2026, 11, 30)
        )
    )
    assert result.savings_goals[0]["contributed_usd"] == "150"
    assert result.savings_goals[0]["remaining_usd"] == "350"


def test_date_range_report_budget_totals_include_unlinked_period_expenses() -> None:
    user_id = uuid4()
    plan = BudgetPlan(
        user_id=user_id,
        year=2026,
        month=11,
        budget_usd=Decimal("500"),
    )
    tx_repo = MagicMock()
    tx_repo.list_by_user.return_value = [
        Transaction(
            user_id=user_id,
            account_id=uuid4(),
            type=TransactionType.EXPENSE,
            amount=Decimal("75"),
            currency=Currency.USD,
            exchange_rate=Decimal("1"),
            date=date(2026, 11, 10),
            amount_usd=Decimal("75"),
        )
    ]
    budget_repo = MagicMock()
    budget_repo.list_by_user.return_value = [plan]
    budget_repo.list_planned_items.return_value = [
        PlannedItem(plan_id=plan.id, category_id=None, planned_amount_usd=Decimal("500"))
    ]

    result = GenerateDateRangeReportUseCase(tx_repo, MagicMock(), budget_repo=budget_repo).execute(
        DateRangeReportQuery(
            user_id=user_id,
            start_date=date(2026, 11, 1),
            end_date=date(2026, 11, 30),
        )
    )

    assert result.budget_totals[0]["actual_usd"] == "75"
