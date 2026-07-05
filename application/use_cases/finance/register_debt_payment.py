from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from domain.entities.finance import DebtPayment, DebtStatus
from domain.exceptions.finance import (
    DebtAlreadyPaidError,
    DebtNotFoundError,
    DebtNotOwnedByUserError,
    DebtPaymentExceedsBalanceError,
)
from domain.repositories.finance import DebtPaymentRepository, DebtRepository


class RegisterDebtPaymentUseCase:
    """Record a payment against a debt. Updates outstanding_balance; auto-marks PAID at zero (BL2)."""

    def __init__(self, debt_repo: DebtRepository, payment_repo: DebtPaymentRepository) -> None:
        self._debt_repo = debt_repo
        self._payment_repo = payment_repo

    def execute(
        self,
        debt_id: UUID,
        user_id: UUID,
        amount: Decimal,
        payment_date: date,
        note: str = "",
    ) -> DebtPayment:
        debt = self._debt_repo.get_by_id(debt_id)
        if debt is None:
            raise DebtNotFoundError(debt_id)
        if debt.user_id != user_id:
            raise DebtNotOwnedByUserError()
        if debt.status == DebtStatus.PAID:
            raise DebtAlreadyPaidError(debt_id)
        if amount > debt.outstanding_balance:
            raise DebtPaymentExceedsBalanceError()

        new_balance = debt.outstanding_balance - amount
        new_status = DebtStatus.PAID if new_balance == Decimal("0") else debt.status
        updated_debt = debt.model_copy(
            update={
                "outstanding_balance": new_balance,
                "status": new_status,
                "updated_at": datetime.now(UTC),
            }
        )
        self._debt_repo.save(updated_debt)

        payment = DebtPayment(
            debt_id=debt_id,
            user_id=user_id,
            amount=amount,
            payment_date=payment_date,
            note=note,
            created_at=datetime.now(UTC),
        )
        return self._payment_repo.save(payment)
