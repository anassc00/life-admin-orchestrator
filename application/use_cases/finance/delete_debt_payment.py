from datetime import UTC, datetime
from uuid import UUID

from domain.exceptions.finance import (
    DebtNotFoundError,
    DebtNotOwnedByUserError,
    DebtPaymentNotFoundError,
)
from domain.repositories.finance import DebtPaymentRepository, DebtRepository


class DeleteDebtPaymentUseCase:
    """Delete a payment and restore the corresponding outstanding_balance on the debt."""

    def __init__(self, debt_repo: DebtRepository, payment_repo: DebtPaymentRepository) -> None:
        self._debt_repo = debt_repo
        self._payment_repo = payment_repo

    def execute(self, payment_id: UUID, user_id: UUID) -> None:
        payment = self._payment_repo.get_by_id(payment_id)
        if payment is None:
            raise DebtPaymentNotFoundError(payment_id)
        if payment.user_id != user_id:
            raise DebtNotOwnedByUserError()

        debt = self._debt_repo.get_by_id(payment.debt_id)
        if debt is None:
            raise DebtNotFoundError(payment.debt_id)

        restored_balance = debt.outstanding_balance + payment.amount
        from domain.entities.finance import DebtStatus

        new_status = DebtStatus.ACTIVE if restored_balance > 0 else debt.status
        updated_debt = debt.model_copy(
            update={
                "outstanding_balance": restored_balance,
                "status": new_status,
                "updated_at": datetime.now(UTC),
            }
        )
        self._debt_repo.save(updated_debt)
        self._payment_repo.delete(payment_id)
