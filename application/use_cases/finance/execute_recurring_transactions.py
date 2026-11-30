"""F10 — Generate actual transactions from active recurring definitions that are due."""

import logging
import uuid
from datetime import date
from decimal import Decimal

from application.dtos.finance import NormalizeMoneyToUsdCommand
from application.use_cases.finance.normalize_money_to_usd import NormalizeMoneyToUsdUseCase
from domain.entities.finance import RecurringTransaction, Transaction
from domain.exceptions.finance import AccountNotFoundError
from domain.repositories.finance import (
    AccountRepository,
    RecurringTransactionRepository,
    TransactionRepository,
)

logger = logging.getLogger(__name__)


class ExecuteRecurringTransactionsUseCase:
    def __init__(
        self,
        rt_repo: RecurringTransactionRepository,
        transaction_repo: TransactionRepository,
        account_repo: AccountRepository,
        money_normalizer: NormalizeMoneyToUsdUseCase | None = None,
    ) -> None:
        self._rt_repo = rt_repo
        self._tx_repo = transaction_repo
        self._account_repo = account_repo
        self._money_normalizer = money_normalizer

    def execute(self, as_of_date: date) -> tuple[int, int]:
        """Generate transactions for all due recurring definitions.

        Returns (created, skipped) counts where *skipped* are entries that
        failed and will be retried on the next run.
        """
        due = self._rt_repo.list_active_due(as_of_date)
        created = 0
        skipped = 0
        for rt in due:
            # DB2 — Idempotency guard: skip if already generated today to prevent
            # duplicate transactions when Celery retries or fires the task twice.
            if rt.last_generated == as_of_date:
                continue
            try:
                self._generate(rt, as_of_date)
                updated = rt.model_copy(update={"last_generated": as_of_date})
                self._rt_repo.save(updated)
                created += 1
            except Exception as exc:
                skipped += 1
                logger.error("Failed to generate recurring tx %s: %s", rt.id, exc)
        return created, skipped

    def _generate(self, rt: RecurringTransaction, on_date: date) -> None:
        account = self._account_repo.get_by_id(rt.account_id)
        if account is None:
            raise AccountNotFoundError(rt.account_id)
        conversion = (
            self._money_normalizer.execute(
                NormalizeMoneyToUsdCommand(amount=rt.amount, currency=rt.currency)
            )
            if self._money_normalizer
            else None
        )
        tx = Transaction(
            id=uuid.uuid4(),
            user_id=rt.user_id,
            account_id=rt.account_id,
            type=rt.type,
            amount=rt.amount,
            currency=rt.currency,
            exchange_rate=(
                Decimal("1") / conversion.rate_to_usd
                if conversion and conversion.rate_to_usd
                else Decimal("1")
            ),
            category_id=rt.category_id,
            description=f"[Auto] {rt.description}",
            date=on_date,
            amount_usd=conversion.amount_usd if conversion else None,
            conversion_source=conversion.source if conversion else None,
            conversion_observed_at=conversion.observed_at if conversion else None,
        )
        self._tx_repo.save(tx)
