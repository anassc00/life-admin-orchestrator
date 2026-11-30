from uuid import UUID

from application.dtos.finance import SavingsDepositContributionResponse
from domain.exceptions.finance import AccountAccessForbiddenError, SavingsGoalNotFoundError
from domain.repositories.finance import SavingsDepositRepository, SavingsGoalRepository


class GetSavingsGoalContributionsUseCase:
    def __init__(
        self,
        savings_goal_repo: SavingsGoalRepository,
        savings_deposit_repo: SavingsDepositRepository,
    ) -> None:
        self._goal_repo = savings_goal_repo
        self._deposit_repo = savings_deposit_repo

    def execute(self, goal_id: UUID, user_id: UUID) -> list[SavingsDepositContributionResponse]:
        goal = self._goal_repo.get_by_id(goal_id)
        if not goal:
            raise SavingsGoalNotFoundError(goal_id)

        if goal.user_id != user_id:
            raise AccountAccessForbiddenError()

        deposits = self._deposit_repo.list_by_goal(goal_id)

        return [
            SavingsDepositContributionResponse(
                deposit_id=deposit.id,
                amount=deposit.amount,
                currency=deposit.currency,
                date=deposit.date,
                notes=deposit.notes,
                entry_type=deposit.entry_type,
                amount_usd=deposit.amount_usd,
            )
            for deposit in deposits
        ]
