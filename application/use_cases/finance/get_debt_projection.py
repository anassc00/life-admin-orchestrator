from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from application.clock import local_date
from domain.exceptions.finance import DebtNotFoundError, DebtNotOwnedByUserError
from domain.repositories.finance import DebtRepository


class GetDebtProjectionUseCase:
    """Month-by-month compound interest amortization projection for a debt (BL2)."""

    def __init__(self, debt_repo: DebtRepository) -> None:
        self._repo = debt_repo

    def execute(self, debt_id: UUID, user_id: UUID, months: int = 12) -> list[dict]:
        debt = self._repo.get_by_id(debt_id)
        if debt is None:
            raise DebtNotFoundError(debt_id)
        if debt.user_id != user_id:
            raise DebtNotOwnedByUserError()

        monthly_rate = debt.interest_rate / Decimal("1200")  # annual % → monthly decimal
        balance = debt.outstanding_balance
        today = local_date()
        projection = []

        for i in range(1, months + 1):
            interest = (balance * monthly_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            projection.append(
                {
                    "month": i,
                    "year": today.year + (today.month + i - 2) // 12,
                    "month_number": ((today.month + i - 2) % 12) + 1,
                    "opening_balance": balance,
                    "interest_accrued": interest,
                    "closing_balance": balance + interest,
                }
            )
            balance = balance + interest

        return projection
