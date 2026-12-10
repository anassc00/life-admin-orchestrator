from application.dtos.finance import DeleteBudgetPlanCommand
from domain.entities.finance import TransactionType
from domain.exceptions.finance import (
    BudgetPlanAccessForbiddenError,
    BudgetPlanHasTransactionsError,
    BudgetPlanNotFoundError,
)
from domain.repositories.finance import BudgetPlanRepository, TransactionRepository


class DeleteBudgetPlanUseCase:
    def __init__(
        self,
        budget_plan_repo: BudgetPlanRepository,
        transaction_repo: TransactionRepository,
    ) -> None:
        self._plan_repo = budget_plan_repo
        self._transaction_repo = transaction_repo

    def execute(self, command: DeleteBudgetPlanCommand) -> None:
        plan = self._plan_repo.get_by_id(command.plan_id)
        if plan is None:
            raise BudgetPlanNotFoundError()
        if plan.user_id != command.user_id:
            raise BudgetPlanAccessForbiddenError()

        has_activity = any(
            tx.budget_plan_id == command.plan_id
            and tx.type in {TransactionType.EXPENSE, TransactionType.SAVINGS}
            for tx in self._transaction_repo.list_by_user(command.user_id, limit=10000)
        )
        if has_activity:
            raise BudgetPlanHasTransactionsError()

        self._plan_repo.delete(command.plan_id)
