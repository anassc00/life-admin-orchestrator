from __future__ import annotations

import calendar
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class SavingsGoalCategory(StrEnum):
    EMERGENCY_FUND = "emergency_fund"
    TRAVEL = "travel"
    EDUCATION = "education"
    INVESTMENT = "investment"
    OTHER = "other"


# --- Finance Enums ---


class AccountType(StrEnum):
    CASH = "cash"
    BANK = "bank"
    WALLET = "wallet"


class Currency(StrEnum):
    VES = "VES"
    USD = "USD"
    USDT = "USDT"


class TransactionType(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"
    EXCHANGE_OUT = "exchange_out"
    EXCHANGE_IN = "exchange_in"
    SAVINGS = "savings"
    SAVINGS_WITHDRAWAL = "savings_withdrawal"


class BudgetPeriodType(StrEnum):
    MONTHLY = "monthly"
    BIWEEKLY = "biweekly"


class BudgetFundingSource(StrEnum):
    INCOME = "income"
    SAVINGS = "savings"
    RESERVE = "reserve"
    OTHER = "other"


class IncomeCategory(StrEnum):
    SALARY = "salary"
    PROFESSIONAL_FEES = "professional_fees"
    OTHER_PAYMENTS = "other_payments"


class ConversionSource(StrEnum):
    FIXED_PARITY = "fixed_parity"
    BCV = "bcv"
    BINANCE = "binance"
    LEGACY_EXCHANGE_RATE = "legacy_exchange_rate"


# --- Finance Entities ---


class Account(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    name: str
    type: AccountType
    supported_currencies: list[Currency]
    default_currencies: list[Currency]
    current_balance: dict[str, str] = {}  # currency -> balance


class Transaction(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    account_id: UUID
    type: TransactionType
    amount: Decimal
    currency: Currency
    exchange_rate: Decimal
    # DEPRECATED: valor del enum IncomeCategory para transacciones de ingreso.
    # La categorización de gastos usa category_id. Se reemplazará por un campo
    # income_category dedicado en v2.0.
    category: IncomeCategory | None = None
    is_base_salary: bool = False
    category_id: UUID | None = None
    description: str | None = None
    date: date
    notes: str | None = None
    related_transaction_id: UUID | None = None
    budget_plan_id: UUID | None = None
    planned_item_id: UUID | None = None
    savings_entry_id: UUID | None = None
    # Immutable conversion snapshot for reporting and audit. Nullable while
    # legacy transactions are being migrated.
    amount_usd: Decimal | None = None
    conversion_source: ConversionSource | None = None
    conversion_observed_at: datetime | None = None


class MoneyConversion(BaseModel):
    """Immutable audit record for normalising an amount to USD."""

    model_config = ConfigDict(frozen=True)

    original_amount: Decimal
    original_currency: Currency
    amount_usd: Decimal
    rate_to_usd: Decimal
    source: ConversionSource
    observed_at: datetime | None = None


class ExpenseCategory(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    name: str
    parent_category_id: UUID | None = None
    is_fixed_expense: bool = False
    default_amount_usd: Decimal = Decimal("0")


class Invoice(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    vendor: str
    amount: Decimal
    currency: Currency = Currency.VES
    due_date: date
    is_paid: bool = False

    def mark_as_paid(self) -> Invoice:
        return self.model_copy(update={"is_paid": True})


class SavingsGoal(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    motive: str
    target_amount_usd: Decimal
    expected_monthly_contribution: Decimal = Decimal("0")
    is_completed: bool = False
    deadline: date | None = None  # SA7 — target completion date
    priority: int = 0  # SA5 — lower = higher priority (0 is top)
    category: SavingsGoalCategory = SavingsGoalCategory.OTHER  # SA8


class SavingsEntryType(StrEnum):
    CONTRIBUTION = "contribution"
    WITHDRAWAL = "withdrawal"


class SavingsDeposit(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    goal_id: UUID
    account_id: UUID
    amount: Decimal
    currency: Currency
    date: date
    notes: str | None = None
    entry_type: SavingsEntryType = SavingsEntryType.CONTRIBUTION
    amount_usd: Decimal | None = None
    conversion_source: ConversionSource | None = None
    conversion_observed_at: datetime | None = None


class BudgetPlan(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    year: int
    month: int
    budget_usd: Decimal
    # Legacy field name retained for migrations/API compatibility; semantically
    # this is optional USD money available for the plan.
    income_usd: Decimal | None = None
    period_type: BudgetPeriodType = BudgetPeriodType.MONTHLY
    biweekly_period: int | None = None  # 1 = days 1-15, 2 = days 16-end
    funding_reference_year: int | None = None
    funding_reference_month: int | None = None

    def period_bounds(self) -> tuple[date, date]:
        """Return the spending dates covered by this budget."""
        first = date(self.year, self.month, 1)
        last_day = calendar.monthrange(self.year, self.month)[1]
        if self.period_type is BudgetPeriodType.MONTHLY:
            return first, date(self.year, self.month, last_day)
        if self.biweekly_period == 1:
            return first, date(self.year, self.month, 15)
        if self.biweekly_period == 2:
            return date(self.year, self.month, 16), date(self.year, self.month, last_day)
        raise ValueError("Selecciona primera o segunda quincena para el presupuesto.")

    def includes_date(self, value: date) -> bool:
        start, end = self.period_bounds()
        return start <= value <= end


class BudgetFundingAllocation(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    plan_id: UUID
    amount_usd: Decimal
    source: BudgetFundingSource
    note: str | None = None


class PlannedItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    plan_id: UUID
    category_id: UUID | None = None  # None = savings bucket
    savings_goal_id: UUID | None = None
    planned_amount_usd: Decimal
    notes: str | None = None


class Expense(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    description: str
    amount: Decimal
    currency: Currency = Currency.VES
    category: str
    date: date
    invoice_id: UUID | None = None
    # DB4 — FK resuelta a ExpenseCategoryModel; None si el string category no
    # coincide con ninguna categoría estructurada del usuario.
    expense_category_id: UUID | None = None


# SA3 — Monthly savings distribution plan


class SavingsDistributionItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    plan_id: UUID
    goal_id: UUID
    planned_usd: Decimal


class SavingsDistributionPlan(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    year: int
    month: int
    total_planned_usd: Decimal
    items: list[SavingsDistributionItem] = []


# DH10 — User-configured exchange rates for a given month
class UserExchangeRate(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    year: int
    month: int
    usd_ves: Decimal  # VES per 1 USD


# F10 — Recurring / scheduled transactions


class Frequency(StrEnum):
    MONTHLY = "monthly"
    WEEKLY = "weekly"


class RecurringTransaction(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    account_id: UUID
    type: TransactionType  # INCOME or EXPENSE only
    amount: Decimal
    currency: Currency
    description: str
    category_id: UUID | None = None  # for EXPENSE
    frequency: Frequency = Frequency.MONTHLY
    # For MONTHLY: day 1-28.  For WEEKLY: 0=Mon … 6=Sun
    day: int = 1
    is_active: bool = True
    last_generated: date | None = None


# DB7 — Monthly financial snapshot for report optimisation


class MonthlySnapshot(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    year: int
    month: int
    income_usd: Decimal
    expenses_usd: Decimal
    savings_usd: Decimal
    net_worth_usd: Decimal
    computed_at: datetime


# BL2 — Debt tracking


class DebtType(StrEnum):
    INFORMAL = "informal"
    LOAN = "loan"
    CREDIT_CARD = "credit_card"


class DebtStatus(StrEnum):
    ACTIVE = "active"
    PAID = "paid"
    CANCELLED = "cancelled"


class Debt(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    creditor: str
    type: DebtType
    currency: Currency
    original_amount: Decimal
    outstanding_balance: Decimal
    interest_rate: Decimal = Decimal("0")
    description: str = ""
    due_date: date | None = None
    status: DebtStatus = DebtStatus.ACTIVE
    created_at: datetime
    updated_at: datetime


class DebtPayment(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    debt_id: UUID
    user_id: UUID
    amount: Decimal
    payment_date: date
    note: str = ""
    created_at: datetime


# BL3 — Reference market rates fetched from external APIs (BCV, Binance)


class RateSource(StrEnum):
    BCV = "bcv"
    BINANCE = "binance"


class MarketRate(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    source: RateSource
    currency_pair: str  # e.g. "USD/VES", "EUR/VES"
    rate: Decimal | None = None
    fetched_at: datetime
    status: str = "success"
    error: str | None = None
