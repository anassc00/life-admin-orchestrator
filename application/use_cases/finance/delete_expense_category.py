from uuid import UUID

from domain.exceptions.finance import (
    AccountAccessForbiddenError,
    ExpenseCategoryNotFoundError,
)
from domain.repositories.finance import ExpenseCategoryRepository


class DeleteExpenseCategoryUseCase:
    def __init__(self, category_repo: ExpenseCategoryRepository) -> None:
        self._category_repo = category_repo

    def execute(self, user_id: UUID, category_id: UUID) -> None:
        category = self._category_repo.get_by_id(category_id)
        if category is None:
            raise ExpenseCategoryNotFoundError(category_id=category_id)
        if category.user_id != user_id:
            raise AccountAccessForbiddenError()
        self._category_repo.delete(category_id)
