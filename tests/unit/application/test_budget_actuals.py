from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from application.dtos.finance import GetBudgetPlanQuery
from application.use_cases.finance.budget_actuals import (
    get_budget_actuals_by_category,
    get_budget_actuals_by_planned_item,
    get_budget_cash_used_usd,
    get_unbudgeted_expenses_usd,
)
from application.use_cases.finance.get_budget_vs_actual_summary import (
    GetBudgetVsActualSummaryUseCase,
)
from domain.entities.finance import BudgetPeriodType, BudgetPlan, PlannedItem, TransactionType


def test_budget_actuals_do_not_mix_same_category_with_different_notes() -> None:
    user_id = uuid4()
    category_id = uuid4()
    plan = BudgetPlan(user_id=user_id, year=2026, month=12, budget_usd=Decimal("100"))
    avellanas = PlannedItem(
        plan_id=plan.id,
        category_id=category_id,
        planned_amount_usd=Decimal("6"),
        notes="Avellanas",
    )
    pepitonas = PlannedItem(
        plan_id=plan.id,
        category_id=category_id,
        planned_amount_usd=Decimal("12"),
        notes="Pepitonas",
    )
    repository = MagicMock()
    repository.list_by_user.return_value = [
        SimpleNamespace(
            type=TransactionType.EXPENSE,
            category_id=category_id,
            budget_plan_id=plan.id,
            planned_item_id=None,
            notes="Pepitonas",
            amount=Decimal("12"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("12"),
        )
    ]

    actuals, unassigned = get_budget_actuals_by_planned_item(
        repository, user_id, plan, [avellanas, pepitonas]
    )

    assert actuals == {pepitonas.id: Decimal("12")}
    assert unassigned == Decimal("0")


def test_only_expenses_linked_to_the_current_plan_are_actuals() -> None:
    user_id = uuid4()
    category_id = uuid4()
    monthly = BudgetPlan(
        user_id=user_id,
        year=2026,
        month=11,
        budget_usd=Decimal("1000"),
        period_type=BudgetPeriodType.MONTHLY,
    )
    biweekly = BudgetPlan(
        user_id=user_id,
        year=2026,
        month=11,
        budget_usd=Decimal("500"),
        period_type=BudgetPeriodType.BIWEEKLY,
        biweekly_period=2,
    )
    repository = MagicMock()
    repository.list_by_user.return_value = [
        SimpleNamespace(
            type=TransactionType.EXPENSE,
            date=date(2026, 11, 10),
            category_id=category_id,
            budget_plan_id=monthly.id,
            amount=Decimal("20"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("20"),
        ),
        SimpleNamespace(
            type=TransactionType.EXPENSE,
            date=date(2026, 11, 20),
            category_id=category_id,
            budget_plan_id=biweekly.id,
            amount=Decimal("30"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("30"),
        ),
    ]

    actuals = get_budget_actuals_by_category(repository, user_id, monthly)

    assert actuals == {category_id: Decimal("20")}


def test_unbudgeted_expenses_are_reported_separately() -> None:
    user_id = uuid4()
    plan = BudgetPlan(
        user_id=user_id,
        year=2026,
        month=11,
        budget_usd=Decimal("100"),
    )
    repository = MagicMock()
    repository.list_by_user.return_value = [
        SimpleNamespace(
            type=TransactionType.EXPENSE,
            date=date(2026, 11, 8),
            budget_plan_id=None,
            amount=Decimal("12.50"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("12.50"),
        )
    ]

    assert get_unbudgeted_expenses_usd(repository, user_id, plan) == Decimal("12.50")


def test_budget_summary_exposes_funds_residuals_and_unbudgeted_amount() -> None:
    user_id = uuid4()
    plan = BudgetPlan(user_id=user_id, year=2026, month=11, budget_usd=Decimal("100"))
    category_id = uuid4()
    transaction_repo = MagicMock()
    transaction_repo.list_by_user.return_value = [
        SimpleNamespace(
            type=TransactionType.EXPENSE,
            date=date(2026, 11, 4),
            category_id=category_id,
            budget_plan_id=None,
            amount=Decimal("10"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("10"),
        )
    ]
    plan_repo = MagicMock()
    plan_repo.get_by_user_and_period.return_value = plan
    plan_repo.list_planned_items.return_value = [
        SimpleNamespace(category_id=category_id, planned_amount_usd=Decimal("40"))
    ]
    plan_repo.list_funding_allocations.return_value = [SimpleNamespace(amount_usd=Decimal("25"))]

    result = GetBudgetVsActualSummaryUseCase(plan_repo, transaction_repo).execute(
        GetBudgetPlanQuery(user_id=user_id, year=2026, month=11)
    )

    assert result.available_funds_usd == Decimal("25")
    assert result.planned_residual_usd == Decimal("40")
    assert result.funded_residual_usd == Decimal("25")
    assert result.unbudgeted_expenses_usd == Decimal("10")


def test_assigned_expenses_and_savings_change_budget_cash_residual() -> None:
    user_id = uuid4()
    plan = BudgetPlan(user_id=user_id, year=2026, month=11, budget_usd=Decimal("100"))
    repository = MagicMock()
    repository.list_by_user.return_value = [
        SimpleNamespace(
            type=TransactionType.EXPENSE,
            date=date(2026, 11, 8),
            budget_plan_id=None,
            amount=Decimal("10"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("10"),
        ),
        SimpleNamespace(
            type=TransactionType.EXPENSE,
            date=date(2026, 11, 8),
            budget_plan_id=plan.id,
            amount=Decimal("7"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("7"),
        ),
        SimpleNamespace(
            type=TransactionType.SAVINGS,
            date=date(2026, 11, 9),
            amount=Decimal("25"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("25"),
        ),
        SimpleNamespace(
            type=TransactionType.SAVINGS_WITHDRAWAL,
            date=date(2026, 11, 10),
            amount=Decimal("5"),
            exchange_rate=Decimal("1"),
            amount_usd=Decimal("5"),
        ),
    ]

    assert get_budget_cash_used_usd(repository, user_id, plan) == Decimal("27")


def test_budget_without_funding_or_planned_categories_still_counts_spending() -> None:
    from application.use_cases.finance.get_budget_plan import GetBudgetPlanUseCase

    user_id = uuid4()
    plan = BudgetPlan(user_id=user_id, year=2026, month=11, budget_usd=Decimal("100"))
    plans = MagicMock()
    plans.get_by_user_and_period.return_value = plan
    plans.list_planned_items.return_value = []
    plans.list_funding_allocations.return_value = []
    transactions = MagicMock()
    transactions.list_by_user.return_value = [
        SimpleNamespace(
            type=TransactionType.EXPENSE,
            date=date(2026, 11, 8),
            category_id=uuid4(),
            budget_plan_id=plan.id,
            amount=Decimal("15"),
            amount_usd=Decimal("15"),
        )
    ]
    query = GetBudgetPlanQuery(user_id=user_id, year=2026, month=11)
    detail = GetBudgetPlanUseCase(plans, transactions, MagicMock()).execute(query)
    summary = GetBudgetVsActualSummaryUseCase(plans, transactions).execute(query)
    for result in (detail, summary):
        assert result.available_funds_usd == Decimal("100")
        assert result.total_actual_usd == Decimal("15")
        assert result.budget_residual_usd == Decimal("85")
