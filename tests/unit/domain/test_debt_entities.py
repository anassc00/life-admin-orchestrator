"""BL2 — Unit tests for Debt and DebtPayment domain entities."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from domain.entities.finance import Currency, Debt, DebtPayment, DebtStatus, DebtType

_USER = uuid4()
_NOW = datetime(2026, 7, 5, 10, 0, tzinfo=UTC)
_TODAY = date(2026, 7, 5)


class TestDebtEntity:
    def test_creates_active_debt_with_defaults(self) -> None:
        debt = Debt(
            user_id=_USER,
            creditor="Banco Nacional",
            type=DebtType.LOAN,
            currency=Currency.USD,
            original_amount=Decimal("1000.00"),
            outstanding_balance=Decimal("1000.00"),
            created_at=_NOW,
            updated_at=_NOW,
        )
        assert debt.status == DebtStatus.ACTIVE
        assert debt.interest_rate == Decimal("0")
        assert debt.description == ""
        assert debt.due_date is None

    def test_debt_is_frozen(self) -> None:
        debt = Debt(
            user_id=_USER,
            creditor="Ana",
            type=DebtType.INFORMAL,
            currency=Currency.USD,
            original_amount=Decimal("500.00"),
            outstanding_balance=Decimal("500.00"),
            created_at=_NOW,
            updated_at=_NOW,
        )
        with pytest.raises(Exception):
            debt.outstanding_balance = Decimal("400.00")  # type: ignore[misc]

    def test_state_transition_via_model_copy(self) -> None:
        debt = Debt(
            user_id=_USER,
            creditor="Ana",
            type=DebtType.INFORMAL,
            currency=Currency.USD,
            original_amount=Decimal("500.00"),
            outstanding_balance=Decimal("500.00"),
            created_at=_NOW,
            updated_at=_NOW,
        )
        paid_debt = debt.model_copy(
            update={"outstanding_balance": Decimal("0"), "status": DebtStatus.PAID}
        )
        assert paid_debt.outstanding_balance == Decimal("0")
        assert paid_debt.status == DebtStatus.PAID
        assert debt.outstanding_balance == Decimal("500.00")  # original unchanged

    def test_debt_types_enum(self) -> None:
        assert DebtType.INFORMAL == "informal"
        assert DebtType.LOAN == "loan"
        assert DebtType.CREDIT_CARD == "credit_card"

    def test_debt_status_enum(self) -> None:
        assert DebtStatus.ACTIVE == "active"
        assert DebtStatus.PAID == "paid"
        assert DebtStatus.CANCELLED == "cancelled"


class TestDebtPaymentEntity:
    def test_creates_payment(self) -> None:
        debt_id = uuid4()
        payment = DebtPayment(
            debt_id=debt_id,
            user_id=_USER,
            amount=Decimal("200.00"),
            payment_date=_TODAY,
            created_at=_NOW,
        )
        assert payment.amount == Decimal("200.00")
        assert payment.debt_id == debt_id
        assert payment.note == ""

    def test_payment_is_frozen(self) -> None:
        debt_id = uuid4()
        payment = DebtPayment(
            debt_id=debt_id,
            user_id=_USER,
            amount=Decimal("200.00"),
            payment_date=_TODAY,
            created_at=_NOW,
        )
        with pytest.raises(Exception):
            payment.amount = Decimal("300.00")  # type: ignore[misc]
