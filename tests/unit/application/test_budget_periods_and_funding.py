from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from application.dtos.finance import (
    AddBudgetFundingCommand,
    CreateBudgetPlanCommand,
    DeleteBudgetFundingCommand,
    UpdateBudgetFundingCommand,
)
from application.use_cases.finance.add_budget_funding import AddBudgetFundingUseCase
from application.use_cases.finance.create_budget_plan import CreateBudgetPlanUseCase
from application.use_cases.finance.delete_budget_funding import DeleteBudgetFundingUseCase
from application.use_cases.finance.update_budget_funding import UpdateBudgetFundingUseCase
from domain.entities.finance import (
    BudgetFundingAllocation,
    BudgetFundingSource,
    BudgetPeriodType,
    BudgetPlan,
)
from domain.exceptions.finance import InvalidBudgetPeriodError


def test_biweekly_period_bounds() -> None:
    plan = BudgetPlan(
        user_id=uuid4(),
        year=2026,
        month=2,
        budget_usd=Decimal("500"),
        period_type=BudgetPeriodType.BIWEEKLY,
        biweekly_period=2,
    )
    assert plan.period_bounds() == (date(2026, 2, 16), date(2026, 2, 28))
    assert plan.includes_date(date(2026, 2, 20))
    assert not plan.includes_date(date(2026, 2, 15))


def test_create_budget_rejects_invalid_biweekly_period() -> None:
    repo = MagicMock()
    use_case = CreateBudgetPlanUseCase(repo)
    with pytest.raises(InvalidBudgetPeriodError):
        use_case.execute(
            CreateBudgetPlanCommand(
                user_id=uuid4(),
                year=2026,
                month=2,
                budget_usd=Decimal("500"),
                period_type=BudgetPeriodType.BIWEEKLY,
                biweekly_period=3,
            )
        )


def test_create_budget_defaults_funding_reference_to_previous_month() -> None:
    repo = MagicMock()
    repo.get_by_user_and_period.return_value = None
    result = CreateBudgetPlanUseCase(repo).execute(
        CreateBudgetPlanCommand(user_id=uuid4(), year=2026, month=1, budget_usd=Decimal("500"))
    )
    assert (result.funding_reference_year, result.funding_reference_month) == (2025, 12)


def test_add_budget_funding_is_usd_and_user_scoped() -> None:
    repo = MagicMock()
    user_id = uuid4()
    plan = BudgetPlan(user_id=user_id, year=2026, month=2, budget_usd=Decimal("500"))
    repo.get_by_id.return_value = plan
    result = AddBudgetFundingUseCase(repo).execute(
        AddBudgetFundingCommand(
            user_id=user_id,
            plan_id=plan.id,
            amount_usd=Decimal("250"),
            source=BudgetFundingSource.SAVINGS,
            note="Emergency reserve",
        )
    )
    assert result.amount_usd == Decimal("250")
    repo.save_funding_allocation.assert_called_once()


def test_update_and_delete_budget_funding_are_user_scoped() -> None:
    repo = MagicMock()
    user_id = uuid4()
    plan = BudgetPlan(user_id=user_id, year=2026, month=2, budget_usd=Decimal("500"))
    allocation = BudgetFundingAllocation(
        plan_id=plan.id,
        amount_usd=Decimal("100"),
        source=BudgetFundingSource.INCOME,
    )
    repo.get_funding_allocation.return_value = allocation
    repo.get_by_id.return_value = plan

    updated = UpdateBudgetFundingUseCase(repo).execute(
        UpdateBudgetFundingCommand(
            user_id=user_id,
            plan_id=plan.id,
            allocation_id=allocation.id,
            amount_usd=Decimal("125"),
            source=BudgetFundingSource.SAVINGS,
        )
    )
    assert updated.amount_usd == Decimal("125")
    repo.save_funding_allocation.assert_called_once()

    DeleteBudgetFundingUseCase(repo).execute(
        DeleteBudgetFundingCommand(
            user_id=user_id, plan_id=plan.id, allocation_id=allocation.id
        )
    )
    repo.delete_funding_allocation.assert_called_once_with(allocation.id)
