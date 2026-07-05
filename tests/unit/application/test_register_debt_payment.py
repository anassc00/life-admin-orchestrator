"""BL2 — Unit tests for RegisterDebtPaymentUseCase and DeleteDebtPaymentUseCase."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from application.use_cases.finance.delete_debt_payment import DeleteDebtPaymentUseCase
from application.use_cases.finance.register_debt import RegisterDebtUseCase
from application.use_cases.finance.register_debt_payment import RegisterDebtPaymentUseCase
from domain.entities.finance import Currency, Debt, DebtPayment, DebtStatus, DebtType
from domain.exceptions.finance import (
    DebtAlreadyPaidError,
    DebtNotFoundError,
    DebtNotOwnedByUserError,
    DebtPaymentExceedsBalanceError,
    DebtPaymentNotFoundError,
)
from domain.repositories.finance import DebtPaymentRepository, DebtRepository

_USER = uuid4()
_NOW = datetime(2026, 7, 5, 10, 0, tzinfo=UTC)
_TODAY = date(2026, 7, 5)


class InMemoryDebtRepository(DebtRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, Debt] = {}

    def save(self, debt: Debt) -> Debt:
        self._store[debt.id] = debt
        return debt

    def get_by_id(self, debt_id: UUID) -> Debt | None:
        return self._store.get(debt_id)

    def list_by_user(self, user_id: UUID) -> list[Debt]:
        return [d for d in self._store.values() if d.user_id == user_id]

    def list_active_by_user(self, user_id: UUID) -> list[Debt]:
        return [
            d
            for d in self._store.values()
            if d.user_id == user_id and d.status == DebtStatus.ACTIVE
        ]

    def delete(self, debt_id: UUID) -> None:
        self._store.pop(debt_id, None)


class InMemoryDebtPaymentRepository(DebtPaymentRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, DebtPayment] = {}

    def save(self, payment: DebtPayment) -> DebtPayment:
        self._store[payment.id] = payment
        return payment

    def get_by_id(self, payment_id: UUID) -> DebtPayment | None:
        return self._store.get(payment_id)

    def list_by_debt(self, debt_id: UUID) -> list[DebtPayment]:
        return [p for p in self._store.values() if p.debt_id == debt_id]

    def delete(self, payment_id: UUID) -> None:
        self._store.pop(payment_id, None)


class TestRegisterDebtPaymentUseCase:
    def _setup(self) -> tuple[InMemoryDebtRepository, InMemoryDebtPaymentRepository, Debt]:
        debt_repo = InMemoryDebtRepository()
        payment_repo = InMemoryDebtPaymentRepository()
        debt = RegisterDebtUseCase(debt_repo).execute(
            user_id=_USER,
            creditor="Banco Nacional",
            type=DebtType.LOAN,
            currency=Currency.USD,
            original_amount=Decimal("1000.00"),
        )
        return debt_repo, payment_repo, debt

    def test_reduces_outstanding_balance(self) -> None:
        debt_repo, payment_repo, debt = self._setup()
        uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        uc.execute(
            debt_id=debt.id,
            user_id=_USER,
            amount=Decimal("300.00"),
            payment_date=_TODAY,
        )
        updated = debt_repo.get_by_id(debt.id)
        assert updated is not None
        assert updated.outstanding_balance == Decimal("700.00")

    def test_persists_payment_record(self) -> None:
        debt_repo, payment_repo, debt = self._setup()
        uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        payment = uc.execute(
            debt_id=debt.id,
            user_id=_USER,
            amount=Decimal("200.00"),
            payment_date=_TODAY,
        )
        assert payment_repo.get_by_id(payment.id) is not None
        assert payment.amount == Decimal("200.00")

    def test_auto_marks_debt_paid_when_balance_zero(self) -> None:
        debt_repo, payment_repo, debt = self._setup()
        uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        uc.execute(
            debt_id=debt.id,
            user_id=_USER,
            amount=Decimal("1000.00"),
            payment_date=_TODAY,
        )
        updated = debt_repo.get_by_id(debt.id)
        assert updated is not None
        assert updated.status == DebtStatus.PAID
        assert updated.outstanding_balance == Decimal("0")

    def test_raises_if_payment_exceeds_balance(self) -> None:
        debt_repo, payment_repo, debt = self._setup()
        uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        with pytest.raises(DebtPaymentExceedsBalanceError):
            uc.execute(
                debt_id=debt.id,
                user_id=_USER,
                amount=Decimal("1500.00"),
                payment_date=_TODAY,
            )

    def test_raises_if_debt_already_paid(self) -> None:
        debt_repo, payment_repo, debt = self._setup()
        uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        uc.execute(debt_id=debt.id, user_id=_USER, amount=Decimal("1000.00"), payment_date=_TODAY)
        with pytest.raises(DebtAlreadyPaidError):
            uc.execute(
                debt_id=debt.id,
                user_id=_USER,
                amount=Decimal("1.00"),
                payment_date=_TODAY,
            )

    def test_raises_if_debt_not_found(self) -> None:
        debt_repo, payment_repo, _ = self._setup()
        uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        with pytest.raises(DebtNotFoundError):
            uc.execute(
                debt_id=uuid4(),
                user_id=_USER,
                amount=Decimal("100.00"),
                payment_date=_TODAY,
            )

    def test_raises_if_not_owner(self) -> None:
        debt_repo, payment_repo, debt = self._setup()
        other = uuid4()
        uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        with pytest.raises(DebtNotOwnedByUserError):
            uc.execute(
                debt_id=debt.id,
                user_id=other,
                amount=Decimal("100.00"),
                payment_date=_TODAY,
            )


class TestDeleteDebtPaymentUseCase:
    def test_restores_outstanding_balance(self) -> None:
        debt_repo = InMemoryDebtRepository()
        payment_repo = InMemoryDebtPaymentRepository()
        debt = RegisterDebtUseCase(debt_repo).execute(
            _USER, "Creditor", DebtType.LOAN, Currency.USD, Decimal("1000.00")
        )
        pay_uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        payment = pay_uc.execute(debt.id, _USER, Decimal("400.00"), _TODAY)
        # Balance should be 600 now
        assert debt_repo.get_by_id(debt.id).outstanding_balance == Decimal("600.00")

        # Delete the payment — balance should restore to 1000
        DeleteDebtPaymentUseCase(debt_repo, payment_repo).execute(payment.id, _USER)
        assert debt_repo.get_by_id(debt.id).outstanding_balance == Decimal("1000.00")

    def test_raises_if_payment_not_found(self) -> None:
        debt_repo = InMemoryDebtRepository()
        payment_repo = InMemoryDebtPaymentRepository()
        with pytest.raises(DebtPaymentNotFoundError):
            DeleteDebtPaymentUseCase(debt_repo, payment_repo).execute(uuid4(), _USER)

    def test_raises_if_payment_not_owned(self) -> None:
        debt_repo = InMemoryDebtRepository()
        payment_repo = InMemoryDebtPaymentRepository()
        debt = RegisterDebtUseCase(debt_repo).execute(
            _USER, "Creditor", DebtType.LOAN, Currency.USD, Decimal("500.00")
        )
        pay_uc = RegisterDebtPaymentUseCase(debt_repo, payment_repo)
        payment = pay_uc.execute(debt.id, _USER, Decimal("100.00"), _TODAY)
        other = uuid4()
        with pytest.raises(DebtNotOwnedByUserError):
            DeleteDebtPaymentUseCase(debt_repo, payment_repo).execute(payment.id, other)
