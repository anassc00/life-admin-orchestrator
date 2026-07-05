from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from domain.entities.finance import Currency, Debt, DebtStatus, DebtType
from domain.repositories.finance import DebtRepository


class RegisterDebtUseCase:
    """Create a new debt with outstanding_balance = original_amount (BL2)."""

    def __init__(self, debt_repo: DebtRepository) -> None:
        self._repo = debt_repo

    def execute(
        self,
        user_id: UUID,
        creditor: str,
        type: DebtType,
        currency: Currency,
        original_amount: Decimal,
        interest_rate: Decimal = Decimal("0"),
        description: str = "",
        due_date: date | None = None,
    ) -> Debt:
        now = datetime.now(UTC)
        debt = Debt(
            user_id=user_id,
            creditor=creditor,
            type=type,
            currency=currency,
            original_amount=original_amount,
            outstanding_balance=original_amount,
            interest_rate=interest_rate,
            description=description,
            due_date=due_date,
            status=DebtStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        return self._repo.save(debt)
