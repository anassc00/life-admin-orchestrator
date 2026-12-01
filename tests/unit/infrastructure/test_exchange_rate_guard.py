"""BUG-1.4 — Regression tests for the Case ORM safe-exchange-rate guard.

Before the BUG-1 fix, `Case(condition=..., then=...)` was silently ignored,
meaning:
  - exchange_rate = 0  →  DB division-by-zero error at runtime
  - exchange_rate = 0  →  row silently dropped from SUM (result understated)

These tests pin the correct behaviour of get_monthly_totals_usd,
get_expenses_by_category_usd, and get_monthly_series after the fix.
"""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from django.test import TestCase

from application.clock import local_date
from infrastructure.django_app.models.finance import AccountModel, TransactionModel
from infrastructure.repositories.finance import DjangoTransactionRepository

YEAR = 2026
MONTH = 1
FIXED_DATE = date(YEAR, MONTH, 15)


class TestSafeExchangeRateGuard(TestCase):
    """BUG-1 regression: Case/When guard for zero exchange_rate."""

    def setUp(self):
        self.user_id = uuid4()
        self.account_id = uuid4()
        AccountModel.objects.create(
            id=self.account_id,
            user_id=self.user_id,
            name="Guard Test Account",
            type="wallet",
            supported_currencies=["USD"],
            default_currencies=["USD"],
        )
        self.repo = DjangoTransactionRepository()

    def _tx(
        self,
        amount: str,
        tx_type: str,
        exchange_rate: str,
        *,
        is_base_salary: bool = False,
        tx_date: date = FIXED_DATE,
    ) -> TransactionModel:
        return TransactionModel.objects.create(
            id=uuid4(),
            user_id=self.user_id,
            account_id=self.account_id,
            type=tx_type,
            amount=Decimal(amount),
            currency="USD",
            exchange_rate=Decimal(exchange_rate),
            is_base_salary=is_base_salary,
            date=tx_date,
        )

    # ── get_monthly_totals_usd ────────────────────────────────────────────

    def test_monthly_totals_usd_zero_rate_does_not_raise(self):
        """exchange_rate=0 must not cause a DB division-by-zero error."""
        self._tx("500", "expense", "0")
        # Must not raise IntegrityError / DataError
        income, expenses = self.repo.get_monthly_totals_usd(self.user_id, YEAR, MONTH)
        assert expenses == Decimal("500")  # 500 / 1 (zero → fallback 1)

    def test_monthly_totals_usd_zero_rate_row_is_included(self):
        """Row with exchange_rate=0 must be counted in the sum, not silently dropped."""
        self._tx("300", "expense", "1")
        self._tx("200", "expense", "0")
        _, expenses = self.repo.get_monthly_totals_usd(self.user_id, YEAR, MONTH)
        assert expenses == Decimal("500")  # 300/1 + 200/1

    def test_monthly_totals_usd_normal_rate_still_applied(self):
        """Normal exchange_rate must still be divided (fix must not break the common case)."""
        self._tx("1000", "expense", "2")
        _, expenses = self.repo.get_monthly_totals_usd(self.user_id, YEAR, MONTH)
        assert expenses == Decimal("500")  # 1000 / 2

    def test_monthly_totals_usd_income_zero_rate_included(self):
        """Any income, including salary or extra, is included in USD totals."""
        self._tx("800", "income", "0", is_base_salary=True)
        self._tx("200", "income", "1", is_base_salary=False)
        income, _ = self.repo.get_monthly_totals_usd(self.user_id, YEAR, MONTH)
        assert income == Decimal("1000")  # 800 / 1 + 200 / 1

    # ── get_expenses_by_category_usd ──────────────────────────────────────

    def test_expenses_by_category_usd_zero_rate_does_not_raise(self):
        """exchange_rate=0 on an expense must not raise DB division-by-zero."""
        self._tx("100", "expense", "0")
        result = self.repo.get_expenses_by_category_usd(self.user_id, YEAR, MONTH)
        assert sum(result.values()) == Decimal("100")  # 100 / 1

    def test_expenses_by_category_usd_zero_rate_row_is_included(self):
        """Row with exchange_rate=0 must appear in category totals, not vanish from SUM."""
        self._tx("200", "expense", "1")
        self._tx("50", "expense", "0")
        result = self.repo.get_expenses_by_category_usd(self.user_id, YEAR, MONTH)
        assert sum(result.values()) == Decimal("250")  # 200/1 + 50/1

    def test_expenses_by_category_usd_normal_rate_still_applied(self):
        """Normal exchange_rate must still be divided correctly."""
        self._tx("400", "expense", "4")
        result = self.repo.get_expenses_by_category_usd(self.user_id, YEAR, MONTH)
        assert sum(result.values()) == Decimal("100")  # 400 / 4

    # ── get_monthly_series ────────────────────────────────────────────────

    def test_monthly_series_zero_rate_does_not_raise(self):
        """exchange_rate=0 in the current month must not raise DB division-by-zero."""
        today = local_date()
        self._tx("150", "expense", "0", tx_date=today)
        result = self.repo.get_monthly_series(self.user_id, months=1)
        assert len(result) == 1
        assert result[0]["expenses_usd"] == Decimal("150")  # 150 / 1

    def test_monthly_series_zero_rate_row_is_included(self):
        """Row with exchange_rate=0 must not be silently excluded from the series."""
        today = local_date()
        self._tx("100", "expense", "1", tx_date=today)
        self._tx("50", "expense", "0", tx_date=today)
        result = self.repo.get_monthly_series(self.user_id, months=1)
        assert result[0]["expenses_usd"] == Decimal("150")  # 100/1 + 50/1

    def test_monthly_series_normal_rate_still_applied(self):
        """Normal exchange_rate must still be divided correctly in the series."""
        today = local_date()
        self._tx("600", "income", "3", tx_date=today)
        result = self.repo.get_monthly_series(self.user_id, months=1)
        assert result[0]["income_usd"] == Decimal("200")  # 600 / 3
