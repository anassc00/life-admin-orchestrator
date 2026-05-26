"""DB7 — Generate (or refresh) a monthly financial snapshot for a closed month."""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from domain.entities.finance import MonthlySnapshot
from domain.repositories.finance import (
    AccountRepository,
    MonthlySnapshotRepository,
    SavingsDepositRepository,
    TransactionRepository,
)


class GenerateMonthlySnapshotUseCase:
    """Materialise a closed month's aggregated financials into monthly_snapshots.

    Idempotent: re-running for the same (user_id, year, month) overwrites the
    previous snapshot via update_or_create, which is safe for corrections and
    back-fill scenarios.

    net_worth_usd reflects the sum of USD/USDT account balances at the moment
    the snapshot is generated (i.e. the end-of-month balance when called from
    the Celery beat task on the first day of the following month).
    """

    def __init__(
        self,
        tx_repo: TransactionRepository,
        savings_deposit_repo: SavingsDepositRepository,
        account_repo: AccountRepository,
        snapshot_repo: MonthlySnapshotRepository,
    ) -> None:
        self._tx_repo = tx_repo
        self._savings_repo = savings_deposit_repo
        self._account_repo = account_repo
        self._snapshot_repo = snapshot_repo

    def execute(self, user_id: UUID, year: int, month: int) -> MonthlySnapshot:
        income_usd, expenses_usd = self._tx_repo.get_monthly_totals_usd(user_id, year, month)
        savings_usd = self._savings_repo.get_monthly_savings_usd(user_id, year, month)

        # Net worth = sum of USD/USDT balances from the materialised balance_cache
        accounts = self._account_repo.list_by_user(user_id)
        net_worth_usd = Decimal("0")
        for account in accounts:
            for currency, balance_str in account.current_balance.items():
                if currency in ("USD", "USDT"):
                    net_worth_usd += Decimal(balance_str)

        snapshot = MonthlySnapshot(
            user_id=user_id,
            year=year,
            month=month,
            income_usd=income_usd,
            expenses_usd=expenses_usd,
            savings_usd=savings_usd,
            net_worth_usd=net_worth_usd,
            computed_at=datetime.now(tz=timezone.utc),
        )
        self._snapshot_repo.save(snapshot)
        return snapshot
