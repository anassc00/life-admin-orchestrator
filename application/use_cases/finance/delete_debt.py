from uuid import UUID

from domain.exceptions.finance import DebtNotFoundError, DebtNotOwnedByUserError
from domain.repositories.finance import DebtRepository


class DeleteDebtUseCase:
    """Permanently delete a debt record."""

    def __init__(self, debt_repo: DebtRepository) -> None:
        self._repo = debt_repo

    def execute(self, debt_id: UUID, user_id: UUID) -> None:
        debt = self._repo.get_by_id(debt_id)
        if debt is None:
            raise DebtNotFoundError(debt_id)
        if debt.user_id != user_id:
            raise DebtNotOwnedByUserError()
        self._repo.delete(debt_id)
