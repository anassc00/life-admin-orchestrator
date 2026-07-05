from uuid import UUID

from domain.entities.finance import Debt
from domain.repositories.finance import DebtRepository


class GetDebtsByUserUseCase:
    """Return all debts for a user (active and paid)."""

    def __init__(self, debt_repo: DebtRepository) -> None:
        self._repo = debt_repo

    def execute(self, user_id: UUID) -> list[Debt]:
        return self._repo.list_by_user(user_id)
