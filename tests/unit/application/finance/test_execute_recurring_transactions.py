"""DB2 — Tests for ExecuteRecurringTransactionsUseCase idempotency guard.

Verifies that if last_generated == as_of_date the use case skips the entry,
preventing duplicate transactions when Celery retries or fires the task twice.
"""

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, call
from uuid import uuid4

import pytest

from application.use_cases.finance.execute_recurring_transactions import (
    ExecuteRecurringTransactionsUseCase,
)
from domain.entities.finance import (
    Account,
    AccountType,
    Currency,
    Frequency,
    RecurringTransaction,
    TransactionType,
)
from domain.repositories.finance import (
    AccountRepository,
    RecurringTransactionRepository,
    TransactionRepository,
)

TODAY = date(2026, 5, 17)
YESTERDAY = date(2026, 5, 16)


def _make_rt(last_generated=None, **kwargs) -> RecurringTransaction:
    defaults = dict(
        id=uuid4(),
        user_id=uuid4(),
        account_id=uuid4(),
        type=TransactionType.EXPENSE,
        amount=Decimal("100.00"),
        currency=Currency.USD,
        description="Netflix",
        frequency=Frequency.MONTHLY,
        day=17,
        is_active=True,
        last_generated=last_generated,
    )
    defaults.update(kwargs)
    return RecurringTransaction(**defaults)


def _make_account(account_id) -> Account:
    return Account(
        id=account_id,
        user_id=uuid4(),
        name="Checking",
        type=AccountType.BANK,
        supported_currencies=[Currency.USD],
        default_currencies=[Currency.USD],
    )


class TestExecuteRecurringTransactionsUseCase:
    def setup_method(self):
        self.rt_repo = MagicMock(spec=RecurringTransactionRepository)
        self.tx_repo = MagicMock(spec=TransactionRepository)
        self.account_repo = MagicMock(spec=AccountRepository)
        self.sut = ExecuteRecurringTransactionsUseCase(
            rt_repo=self.rt_repo,
            transaction_repo=self.tx_repo,
            account_repo=self.account_repo,
        )

    def test_generates_transaction_when_not_yet_run_today(self):
        rt = _make_rt(last_generated=YESTERDAY)
        self.rt_repo.list_active_due.return_value = [rt]
        self.account_repo.get_by_id.return_value = _make_account(rt.account_id)

        result = self.sut.execute(TODAY)

        assert result == (1, 0)
        self.tx_repo.save.assert_called_once()
        self.rt_repo.save.assert_called_once()

    def test_skips_when_already_generated_today(self):
        """DB2 — core guard: same-day re-fire must produce zero transactions."""
        rt = _make_rt(last_generated=TODAY)
        self.rt_repo.list_active_due.return_value = [rt]

        result = self.sut.execute(TODAY)

        assert result == (0, 0)
        self.tx_repo.save.assert_not_called()
        self.rt_repo.save.assert_not_called()

    def test_never_skips_when_last_generated_is_none(self):
        """First-ever run (last_generated=None) must always execute."""
        rt = _make_rt(last_generated=None)
        self.rt_repo.list_active_due.return_value = [rt]
        self.account_repo.get_by_id.return_value = _make_account(rt.account_id)

        result = self.sut.execute(TODAY)

        assert result == (1, 0)
        self.tx_repo.save.assert_called_once()

    def test_second_call_same_day_is_idempotent(self):
        """Simulates Celery retry: second execute() call on same day is a no-op."""
        rt = _make_rt(last_generated=YESTERDAY)
        self.rt_repo.list_active_due.return_value = [rt]
        self.account_repo.get_by_id.return_value = _make_account(rt.account_id)

        # First call — should generate
        self.sut.execute(TODAY)
        assert self.tx_repo.save.call_count == 1

        # Simulate updated rt returned on second call (last_generated = TODAY)
        rt_updated = rt.model_copy(update={"last_generated": TODAY})
        self.rt_repo.list_active_due.return_value = [rt_updated]

        # Second call — should be skipped
        self.sut.execute(TODAY)
        assert self.tx_repo.save.call_count == 1  # still only 1 total

    def test_returns_count_of_created_transactions(self):
        """Two due RTs on different accounts both generate on first run."""
        rt1 = _make_rt(last_generated=YESTERDAY)
        rt2 = _make_rt(last_generated=YESTERDAY)
        self.rt_repo.list_active_due.return_value = [rt1, rt2]
        self.account_repo.get_by_id.side_effect = [
            _make_account(rt1.account_id),
            _make_account(rt2.account_id),
        ]

        result = self.sut.execute(TODAY)

        assert result == (2, 0)
        assert self.tx_repo.save.call_count == 2

    def test_mixed_due_list_skips_already_generated(self):
        """When the due list contains one fresh and one already-generated, only the fresh one runs."""
        rt_fresh = _make_rt(last_generated=YESTERDAY)
        rt_done = _make_rt(last_generated=TODAY)
        self.rt_repo.list_active_due.return_value = [rt_fresh, rt_done]
        self.account_repo.get_by_id.return_value = _make_account(rt_fresh.account_id)

        result = self.sut.execute(TODAY)

        assert result == (1, 0)
        self.tx_repo.save.assert_called_once()
