from application.dtos.finance import CategorizeExpenseCommand, ExpenseCategorizedResponse
from domain.entities.finance import Expense
from domain.repositories.finance import ExpenseCategoryRepository, ExpenseRepository


class CategorizeExpenseUseCase:
    def __init__(
        self,
        expense_repo: ExpenseRepository,
        category_repo: ExpenseCategoryRepository,  # DB4
    ) -> None:
        self._repo = expense_repo
        self._cat_repo = category_repo  # DB4

    def execute(self, command: CategorizeExpenseCommand) -> ExpenseCategorizedResponse:
        # DB4 — attempt exact-match resolution of the AI category string to a
        # structured user category.  Falls back to None if no match is found.
        resolved = self._cat_repo.get_by_name(command.user_id, command.category)

        expense = Expense(
            user_id=command.user_id,
            description=command.description,
            amount=command.amount,
            currency=command.currency,
            category=command.category,
            date=command.date,
            invoice_id=command.invoice_id,
            expense_category_id=resolved.id if resolved else None,
        )
        self._repo.save(expense)
        return ExpenseCategorizedResponse(expense_id=expense.id, category=expense.category)
