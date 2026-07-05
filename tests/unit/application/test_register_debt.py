"""BL2 — Unit tests for RegisterDebtUseCase and related use cases."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from application.use_cases.finance.delete_debt import DeleteDebtUseCase
from application.use_cases.finance.get_debts_by_user import GetDebtsByUserUseCase
from application.use_cases.finance.register_debt import RegisterDebtUseCase
from domain.entities.finance import Currency, Debt, DebtStatus, DebtType
from domain.exceptions.finance import DebtNotFoundError, DebtNotOwnedByUserError
from domain.repositories.finance import DebtRepository

_USER = uuid4()
_OTHER_USER = uuid4()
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


class TestRegisterDebtUseCase:
    def test_creates_debt_with_outstanding_balance_equal_to_original(self) -> None:
        repo = InMemoryDebtRepository()
        uc = RegisterDebtUseCase(repo)
        debt = uc.execute(
            user_id=_USER,
            creditor="Banco Nacional",
            type=DebtType.LOAN,
            currency=Currency.USD,
            original_amount=Decimal("5000.00"),
            interest_rate=Decimal("12.5"),
            description="Personal loan",
        )
        assert debt.user_id == _USER
        assert debt.creditor == "Banco Nacional"
        assert debt.original_amount == Decimal("5000.00")
        assert debt.outstanding_balance == Decimal("5000.00")
        assert debt.interest_rate == Decimal("12.5")
        assert debt.status == DebtStatus.ACTIVE

    def test_persists_debt(self) -> None:
        repo = InMemoryDebtRepository()
        uc = RegisterDebtUseCase(repo)
        debt = uc.execute(
            user_id=_USER,
            creditor="Ana",
            type=DebtType.INFORMAL,
            currency=Currency.USD,
            original_amount=Decimal("200.00"),
        )
        assert repo.get_by_id(debt.id) is not None

    def test_creates_informal_debt_with_zero_interest(self) -> None:
        repo = InMemoryDebtRepository()
        uc = RegisterDebtUseCase(repo)
        debt = uc.execute(
            user_id=_USER,
            creditor="Friend",
            type=DebtType.INFORMAL,
            currency=Currency.USD,
            original_amount=Decimal("100.00"),
        )
        assert debt.interest_rate == Decimal("0")

    def test_sets_optional_due_date(self) -> None:
        repo = InMemoryDebtRepository()
        uc = RegisterDebtUseCase(repo)
        debt = uc.execute(
            user_id=_USER,
            creditor="Bank",
            type=DebtType.LOAN,
            currency=Currency.USD,
            original_amount=Decimal("3000.00"),
            due_date=date(2027, 12, 31),
        )
        assert debt.due_date == date(2027, 12, 31)


class TestGetDebtsByUserUseCase:
    def test_returns_empty_for_new_user(self) -> None:
        repo = InMemoryDebtRepository()
        uc = GetDebtsByUserUseCase(repo)
        assert uc.execute(_USER) == []

    def test_returns_only_user_debts(self) -> None:
        repo = InMemoryDebtRepository()
        register = RegisterDebtUseCase(repo)
        register.execute(_USER, "Creditor A", DebtType.LOAN, Currency.USD, Decimal("1000.00"))
        register.execute(_OTHER_USER, "Creditor B", DebtType.LOAN, Currency.USD, Decimal("500.00"))
        result = GetDebtsByUserUseCase(repo).execute(_USER)
        assert len(result) == 1
        assert result[0].user_id == _USER


class TestDeleteDebtUseCase:
    def test_deletes_existing_debt(self) -> None:
        repo = InMemoryDebtRepository()
        debt = RegisterDebtUseCase(repo).execute(
            _USER, "Creditor", DebtType.INFORMAL, Currency.USD, Decimal("300.00")
        )
        DeleteDebtUseCase(repo).execute(debt.id, _USER)
        assert repo.get_by_id(debt.id) is None

    def test_raises_if_debt_not_found(self) -> None:
        repo = InMemoryDebtRepository()
        with pytest.raises(DebtNotFoundError):
            DeleteDebtUseCase(repo).execute(uuid4(), _USER)

    def test_raises_if_not_owner(self) -> None:
        repo = InMemoryDebtRepository()
        debt = RegisterDebtUseCase(repo).execute(
            _USER, "Creditor", DebtType.INFORMAL, Currency.USD, Decimal("300.00")
        )
        with pytest.raises(DebtNotOwnedByUserError):
            DeleteDebtUseCase(repo).execute(debt.id, _OTHER_USER)
