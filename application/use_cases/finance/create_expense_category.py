from application.dtos.finance import CreateExpenseCategoryCommand, ExpenseCategoryCreatedResponse
from domain.entities.finance import ExpenseCategory
from domain.exceptions.finance import AccountAccessForbiddenError, ExpenseCategoryAlreadyExistsError
from domain.repositories.finance import ExpenseCategoryRepository


class CreateExpenseCategoryUseCase:
    def __init__(self, category_repo: ExpenseCategoryRepository) -> None:
        self._category_repo = category_repo

    def execute(self, command: CreateExpenseCategoryCommand) -> ExpenseCategoryCreatedResponse:
        if self._category_repo.exists_by_name_and_user(command.name, command.user_id):
            raise ExpenseCategoryAlreadyExistsError(command.name)

        if command.parent_category_id is not None:
            parent = self._category_repo.get_by_id(command.parent_category_id)
            if parent is None or parent.user_id != command.user_id:
                raise AccountAccessForbiddenError()

        category = ExpenseCategory(
            user_id=command.user_id,
            name=command.name,
            parent_category_id=command.parent_category_id,
            is_fixed_expense=command.is_fixed_expense,
            default_amount_usd=command.default_amount_usd,
        )
        self._category_repo.save(category)

        return ExpenseCategoryCreatedResponse(
            category_id=category.id,
            name=category.name,
            parent_category_id=category.parent_category_id,
            is_fixed_expense=category.is_fixed_expense,
            default_amount_usd=category.default_amount_usd,
        )
