from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from domain.entities.finance import (
    AccountType,
    BudgetFundingSource,
    BudgetPeriodType,
    ConversionSource,
    Currency,
    DebtStatus,
    DebtType,
    IncomeCategory,
    MoneyConversion,
    SavingsEntryType,
    TransactionType,
)

# --- Account ---


class RegisterAccountCommand(BaseModel):
    user_id: UUID
    name: str
    type: AccountType
    supported_currencies: list[Currency]
    default_currencies: list[Currency]


class AccountRegisteredResponse(BaseModel):
    account_id: UUID
    name: str
    type: AccountType


class AccountSummaryResponse(BaseModel):
    account_id: UUID
    name: str
    type: AccountType
    supported_currencies: list[Currency]
    default_currencies: list[Currency]
    current_balance: dict[str, str] = {}


class GetAccountsByUserQuery(BaseModel):
    user_id: UUID


class UpdateAccountCommand(BaseModel):
    user_id: UUID
    account_id: UUID
    name: str
    type: AccountType
    supported_currencies: list[Currency]
    default_currencies: list[Currency]


class AccountUpdatedResponse(BaseModel):
    account_id: UUID
    name: str
    type: AccountType
    supported_currencies: list[Currency]
    default_currencies: list[Currency]


# --- Income ---


class RegisterIncomeCommand(BaseModel):
    user_id: UUID
    account_id: UUID
    amount: Decimal
    currency: Currency
    category: IncomeCategory
    # Deprecated input kept for old clients; production DI ignores it and
    # derives the rate from the persisted market snapshot.
    exchange_rate: Decimal = Decimal("1")
    is_base_salary: bool = False
    date: date
    notes: str | None = None
    budget_plan_id: UUID | None = None


class IncomeRegisteredResponse(BaseModel):
    transaction_id: UUID
    type: TransactionType
    amount: Decimal
    currency: Currency
    is_base_salary: bool = False
    notes: str | None = None


class NormalizeMoneyToUsdCommand(BaseModel):
    amount: Decimal
    currency: Currency


class NormalizedMoneyResponse(BaseModel):
    original_amount: Decimal
    original_currency: Currency
    amount_usd: Decimal
    rate_to_usd: Decimal
    source: ConversionSource
    observed_at: datetime | None = None

    @classmethod
    def from_conversion(cls, conversion: MoneyConversion) -> "NormalizedMoneyResponse":
        return cls(**conversion.model_dump())


# --- Currency Exchange ---


class RegisterCurrencyExchangeCommand(BaseModel):
    user_id: UUID
    source_account_id: UUID
    dest_account_id: UUID
    amount_out: Decimal
    currency_out: Currency
    amount_in: Decimal
    currency_in: Currency
    date: date
    notes: str | None = None
    # Deprecated input; the use case calculates the effective rate from both amounts.
    exchange_rate: Decimal = Decimal("1")


class CurrencyExchangeRegisteredResponse(BaseModel):
    tx_out_id: UUID
    tx_in_id: UUID
    amount_out: Decimal
    currency_out: Currency
    amount_in: Decimal
    currency_in: Currency
    exchange_rate: Decimal


# --- Edit Transaction ---


class DeleteTransactionCommand(BaseModel):
    user_id: UUID
    transaction_id: UUID
    password: str


class TransactionDeletedResponse(BaseModel):
    transaction_id: UUID
    related_transaction_id: UUID | None = None


class EditTransactionCommand(BaseModel):
    user_id: UUID
    transaction_id: UUID
    password: str
    account_id: UUID | None = None
    amount: Decimal | None = None
    currency: Currency | None = None
    date: str | None = None  # Accept string, parse in use case
    description: str | None = None
    exchange_rate: Decimal | None = None
    notes: str | None = None
    category_id: UUID | None = None  # F5
    budget_plan_id: UUID | None = None
    planned_item_id: UUID | None = None


class TransactionEditedResponse(BaseModel):
    transaction_id: UUID
    account_id: UUID
    amount: Decimal
    currency: Currency
    date: date
    description: str | None = None
    exchange_rate: Decimal
    notes: str | None = None
    budget_plan_id: UUID | None = None
    planned_item_id: UUID | None = None


class GetTransactionsByUserQuery(BaseModel):
    user_id: UUID
    year: int | None = None
    month: int | None = None
    # F7 — additional filters
    account_id: UUID | None = None
    tx_type: TransactionType | None = None
    category_id: UUID | None = None
    min_amount: Decimal | None = None
    max_amount: Decimal | None = None
    # F1 — pagination
    limit: int = 100
    offset: int = 0


class TransactionListItemResponse(BaseModel):
    transaction_id: UUID
    account_id: UUID
    type: TransactionType
    amount: Decimal
    currency: Currency
    exchange_rate: Decimal
    amount_usd: Decimal | None = None
    conversion_source: str | None = None
    category: IncomeCategory | None = None
    category_id: UUID | None = None
    description: str | None = None
    is_base_salary: bool = False
    date: date
    notes: str | None = None
    related_transaction_id: UUID | None = None
    budget_plan_id: UUID | None = None
    planned_item_id: UUID | None = None


# --- Invoice ---


class CreateInvoiceCommand(BaseModel):
    user_id: UUID
    vendor: str
    amount: Decimal
    currency: str = "VES"
    due_date: date


class InvoiceCreatedResponse(BaseModel):
    invoice_id: UUID
    vendor: str
    amount: Decimal
    currency: str
    status: str = "created"


class ProcessInvoiceCommand(BaseModel):
    user_id: UUID
    invoice_id: UUID
    # Provide account_id to create the corresponding expense transaction on payment
    account_id: UUID | None = None
    exchange_rate: Decimal = Decimal("1")


class InvoiceProcessedResponse(BaseModel):
    invoice_id: UUID
    status: str
    transaction_id: UUID | None = None


# --- Expense ---


class CategorizeExpenseCommand(BaseModel):
    user_id: UUID
    description: str
    amount: Decimal
    currency: str = "VES"
    date: date
    category: str
    invoice_id: UUID | None = None


class ExpenseCategorizedResponse(BaseModel):
    expense_id: UUID
    category: str


# --- Monthly Financial Summary ---


class GetMonthlyFinancialSummaryQuery(BaseModel):
    user_id: UUID
    year: int
    month: int
    income_start_date: date | None = None
    period_start_date: date | None = None
    period_end_date: date | None = None


class MonthlyFinancialSummaryResponse(BaseModel):
    year: int
    month: int
    total_income_usd: Decimal
    total_expenses_usd: Decimal
    total_savings_usd: Decimal
    budget_usd: Decimal = Decimal("0")
    balance_usd: Decimal
    period_start_date: date | None = None
    period_end_date: date | None = None
    has_data: bool = False


# --- Savings Goals ---


class CreateSavingsGoalCommand(BaseModel):
    user_id: UUID
    motive: str
    target_amount_usd: Decimal
    expected_monthly_contribution: Decimal = Decimal("0")


class SavingsGoalCreatedResponse(BaseModel):
    goal_id: UUID
    user_id: UUID
    motive: str
    target_amount_usd: Decimal
    expected_monthly_contribution: Decimal = Decimal("0")
    is_completed: bool = False


class SavingsGoalSummaryResponse(BaseModel):
    goal_id: UUID
    motive: str
    target_amount_usd: Decimal
    deposited_usd: Decimal
    expected_monthly_contribution: Decimal = Decimal("0")
    is_completed: bool


class EditSavingsGoalCommand(BaseModel):
    user_id: UUID
    goal_id: UUID
    motive: str | None = None
    target_amount_usd: Decimal | None = None
    expected_monthly_contribution: Decimal | None = None


class SavingsDepositContributionResponse(BaseModel):
    deposit_id: UUID
    amount: Decimal
    currency: Currency
    date: date
    notes: str | None = None
    entry_type: SavingsEntryType = SavingsEntryType.CONTRIBUTION
    amount_usd: Decimal | None = None


class GetSavingsGoalsQuery(BaseModel):
    user_id: UUID


# --- Savings Deposits ---


class DepositToSavingsCommand(BaseModel):
    user_id: UUID
    goal_id: UUID
    account_id: UUID
    amount: Decimal
    currency: Currency
    date: date
    notes: str | None = None
    budget_plan_id: UUID | None = None
    planned_item_id: UUID | None = None


class WithdrawFromSavingsCommand(BaseModel):
    user_id: UUID
    goal_id: UUID
    account_id: UUID
    amount: Decimal
    currency: Currency
    date: date
    notes: str | None = None


class SavingsDepositCreatedResponse(BaseModel):
    deposit_id: UUID
    goal_id: UUID
    amount: Decimal
    currency: Currency
    entry_type: SavingsEntryType = SavingsEntryType.CONTRIBUTION


# --- Budget Plan ---


# --- Expense Categories ---


class CreateExpenseCategoryCommand(BaseModel):
    user_id: UUID
    name: str
    parent_category_id: UUID | None = None
    is_fixed_expense: bool = False
    default_amount_usd: Decimal = Decimal("0")


class ExpenseCategoryCreatedResponse(BaseModel):
    category_id: UUID
    name: str
    parent_category_id: UUID | None = None
    is_fixed_expense: bool
    default_amount_usd: Decimal


class GetExpenseCategoriesQuery(BaseModel):
    user_id: UUID


class ExpenseCategoryResponse(BaseModel):
    category_id: UUID
    name: str
    parent_category_id: UUID | None = None
    is_fixed_expense: bool
    default_amount_usd: Decimal


# --- Register Expense ---


class RegisterExpenseCommand(BaseModel):
    user_id: UUID
    account_id: UUID
    category_name: str
    category_id: UUID | None = None
    amount: Decimal
    currency: Currency
    date: date
    # Deprecated input kept for old clients; production DI ignores it.
    exchange_rate: Decimal = Decimal("1")
    description: str | None = None
    notes: str | None = None
    budget_plan_id: UUID | None = None
    planned_item_id: UUID | None = None
    savings_entry_id: UUID | None = None


class UseSavingsForExpenseCommand(BaseModel):
    user_id: UUID
    goal_id: UUID
    account_id: UUID
    category_name: str
    amount: Decimal
    currency: Currency
    date: date
    description: str | None = None
    notes: str | None = None


class ExpenseRegisteredResponse(BaseModel):
    transaction_id: UUID
    amount: Decimal
    currency: Currency
    category_id: UUID
    description: str | None = None


# --- Reports ---


class GenerateMonthlyReportQuery(BaseModel):
    year: int
    month: int


class MonthlyReportResponse(BaseModel):
    year: int
    month: int
    total_expenses: Decimal
    total_invoices: int
    unpaid_invoices: int
    expenses_by_category: dict[str, Decimal]


# --- Delete Account (F6) ---


class DeleteAccountCommand(BaseModel):
    user_id: UUID
    account_id: UUID


class AccountDeletedResponse(BaseModel):
    account_id: UUID


# --- Account Balance History (F8) ---


class GetAccountBalanceHistoryQuery(BaseModel):
    user_id: UUID
    account_id: UUID
    months: int = 6


class AccountBalanceHistoryItem(BaseModel):
    year: int
    month: int
    income: Decimal
    expenses: Decimal
    net: Decimal


class AccountBalanceHistoryResponse(BaseModel):
    account_id: UUID
    items: list[AccountBalanceHistoryItem]


# --- Reverse Transaction (F9) ---


class ReverseTransactionCommand(BaseModel):
    user_id: UUID
    transaction_id: UUID
    password: str


class TransactionReversedResponse(BaseModel):
    original_transaction_id: UUID
    reversal_transaction_id: UUID
    amount: Decimal
    currency: Currency
    date: date
    related_reversal_transaction_id: UUID | None = None


# ─────────────────────────────────────────────
# SPRINT 3 — Budget Plan
# ─────────────────────────────────────────────


class CreateBudgetPlanCommand(BaseModel):
    user_id: UUID
    year: int
    month: int
    budget_usd: Decimal
    income_usd: Decimal | None = None  # B8
    period_type: BudgetPeriodType = BudgetPeriodType.MONTHLY
    biweekly_period: int | None = None
    funding_reference_year: int | None = None
    funding_reference_month: int | None = None


class BudgetPlanCreatedResponse(BaseModel):
    plan_id: UUID
    user_id: UUID
    year: int
    month: int
    budget_usd: Decimal
    income_usd: Decimal | None = None
    period_type: BudgetPeriodType = BudgetPeriodType.MONTHLY
    biweekly_period: int | None = None
    funding_reference_year: int | None = None
    funding_reference_month: int | None = None


class AddBudgetFundingCommand(BaseModel):
    user_id: UUID
    plan_id: UUID
    amount_usd: Decimal
    source: BudgetFundingSource
    note: str | None = None


class UpdateBudgetFundingCommand(AddBudgetFundingCommand):
    allocation_id: UUID


class DeleteBudgetFundingCommand(BaseModel):
    user_id: UUID
    plan_id: UUID
    allocation_id: UUID


class BudgetFundingResponse(BaseModel):
    allocation_id: UUID
    plan_id: UUID
    amount_usd: Decimal
    source: BudgetFundingSource
    note: str | None = None


class SetPlannedItemCommand(BaseModel):
    user_id: UUID
    plan_id: UUID
    category_id: UUID | None = None  # None = savings bucket
    savings_goal_id: UUID | None = None
    planned_amount_usd: Decimal
    notes: str | None = None


class MovePlannedItemCommand(BaseModel):
    user_id: UUID
    source_plan_id: UUID
    item_id: UUID
    destination_plan_id: UUID


class PlannedItemResponse(BaseModel):
    item_id: UUID
    plan_id: UUID
    category_id: UUID | None
    savings_goal_id: UUID | None = None
    planned_amount_usd: Decimal
    notes: str | None = None


class GetBudgetPlanQuery(BaseModel):
    user_id: UUID
    year: int
    month: int
    period_type: BudgetPeriodType = BudgetPeriodType.MONTHLY
    biweekly_period: int | None = None


class BudgetPlanItemDetailResponse(BaseModel):
    item_id: UUID
    category_id: UUID | None
    savings_goal_id: UUID | None = None
    category_name: str | None
    planned_usd: Decimal
    actual_usd: Decimal
    deviation_usd: Decimal
    deviation_pct: Decimal
    over_budget: bool  # B9
    notes: str | None = None


class BudgetPlanDetailResponse(BaseModel):
    plan_id: UUID
    user_id: UUID
    year: int
    month: int
    budget_usd: Decimal
    income_usd: Decimal | None
    period_type: BudgetPeriodType = BudgetPeriodType.MONTHLY
    biweekly_period: int | None = None
    funding_reference_year: int | None = None
    funding_reference_month: int | None = None
    available_funds_usd: Decimal = Decimal("0")
    funding_allocations: list[BudgetFundingResponse] = []
    total_planned_usd: Decimal
    total_actual_usd: Decimal
    planned_residual_usd: Decimal = Decimal("0")
    funded_residual_usd: Decimal = Decimal("0")
    budget_residual_usd: Decimal = Decimal("0")
    items: list[BudgetPlanItemDetailResponse]


class BudgetVsActualSummaryResponse(BaseModel):
    plan_id: UUID
    year: int
    month: int
    budget_usd: Decimal
    total_planned_usd: Decimal
    total_actual_usd: Decimal
    pct_executed: Decimal
    over_budget_categories: int
    available_funds_usd: Decimal = Decimal("0")
    planned_residual_usd: Decimal = Decimal("0")
    funded_residual_usd: Decimal = Decimal("0")
    budget_residual_usd: Decimal = Decimal("0")
    unbudgeted_expenses_usd: Decimal = Decimal("0")


class DeletePlannedItemCommand(BaseModel):
    user_id: UUID
    plan_id: UUID
    item_id: UUID | None = None
    category_id: UUID | None = None  # None = savings bucket


class UpdateBudgetPlanCommand(BaseModel):
    user_id: UUID
    plan_id: UUID
    budget_usd: Decimal


class DeleteBudgetPlanCommand(BaseModel):
    user_id: UUID
    plan_id: UUID


class CopyBudgetPlanCommand(BaseModel):
    user_id: UUID
    plan_id: UUID  # destination plan (current month)


# ─────────────────────────────────────────────
# SPRINT 5 — Savings Projections
# ─────────────────────────────────────────────


class SavingsProjectionResponse(BaseModel):
    goal_id: UUID
    motive: str
    target_amount_usd: Decimal
    deposited_usd: Decimal
    remaining_usd: Decimal
    expected_monthly_contribution: Decimal
    months_to_completion: int | None
    projected_completion_date: date | None
    deadline: date | None
    priority: int


class GetSavingsRateQuery(BaseModel):
    user_id: UUID
    months: int = 6


class SavingsRateMonthItem(BaseModel):
    year: int
    month: int
    income_usd: Decimal
    savings_usd: Decimal
    rate_pct: Decimal


class SavingsRateResponse(BaseModel):
    months: list[SavingsRateMonthItem]
    avg_rate_pct: Decimal


class SavingsDashboardGoalItem(BaseModel):
    expected_monthly_contribution: Decimal = Decimal("0")
    goal_id: UUID
    motive: str
    target_amount_usd: Decimal
    deposited_usd: Decimal
    deposited_this_month_usd: Decimal
    progress_pct: Decimal
    is_completed: bool
    deadline: date | None
    priority: int


class SavingsDashboardResponse(BaseModel):
    year: int
    month: int
    saved_this_month_usd: Decimal
    savings_rate_pct: Decimal
    active_goals_count: int
    completed_goals_count: int
    goals: list[SavingsDashboardGoalItem]


class SavingsDistributionItemCommand(BaseModel):
    goal_id: UUID
    planned_usd: Decimal


class CreateSavingsDistributionCommand(BaseModel):
    user_id: UUID
    year: int
    month: int
    items: list[SavingsDistributionItemCommand]


class SavingsDistributionResponse(BaseModel):
    plan_id: UUID
    year: int
    month: int
    total_planned_usd: Decimal
    items: list[dict]


class SuggestSavingsDistributionResponse(BaseModel):
    monthly_budget_usd: Decimal
    suggestions: list[dict]


# ─────────────────────────────────────────────
# SPRINT 6 — Dashboard Core
# ─────────────────────────────────────────────


class NetWorthBreakdownItem(BaseModel):
    account_id: UUID
    name: str
    type: str
    balances: dict[str, str]
    usd_equivalent: Decimal


class NetWorthResponse(BaseModel):
    total_usd: Decimal  # net = gross_assets - liabilities (BL2)
    gross_assets_usd: Decimal
    liabilities_usd: Decimal
    cash_usd: Decimal
    bank_usd: Decimal
    wallet_usd: Decimal
    accounts: list[NetWorthBreakdownItem]


class FinanceTrendMonthItem(BaseModel):
    year: int
    month: int
    income_usd: Decimal
    expenses_usd: Decimal
    savings_usd: Decimal
    balance_usd: Decimal


class FinanceTrendResponse(BaseModel):
    months: list[FinanceTrendMonthItem]


class ExpenseBreakdownItem(BaseModel):
    category_id: UUID | None
    category_name: str | None
    total_usd: Decimal
    pct_of_total: Decimal


class ExpenseBreakdownResponse(BaseModel):
    year: int
    month: int
    total_expenses_usd: Decimal
    items: list[ExpenseBreakdownItem]


class UpcomingInvoiceItem(BaseModel):
    invoice_id: UUID
    vendor: str
    amount: Decimal
    currency: str
    due_date: date
    days_until_due: int
    is_overdue: bool


class UpcomingInvoicesResponse(BaseModel):
    invoices: list[UpcomingInvoiceItem]


class FinanceDashboardResponse(BaseModel):
    net_worth_usd: Decimal
    accounts: list[NetWorthBreakdownItem] = []
    monthly_summary: "MonthlyFinancialSummaryResponse"
    budget_status: "BudgetVsActualSummaryResponse | None"
    savings_overview: "SavingsDashboardResponse"
    upcoming_invoices: list[UpcomingInvoiceItem]
    conversion_reference: list[dict[str, object]] = []
    generated_at: datetime


# ─────────────────────────────────────────────
# SPRINT 7 — Annual Report & Cashflow
# ─────────────────────────────────────────────


class AnnualReportMonthItem(BaseModel):
    month: int
    income_usd: Decimal
    expenses_usd: Decimal
    savings_usd: Decimal
    balance_usd: Decimal


class AnnualReportResponse(BaseModel):
    year: int
    months: list[AnnualReportMonthItem]
    total_income_usd: Decimal
    total_expenses_usd: Decimal
    total_savings_usd: Decimal
    peak_expense_month: int | None
    peak_savings_month: int | None
    dominant_category_by_quarter: dict[str, str | None]


class DateRangeReportQuery(BaseModel):
    user_id: UUID
    start_date: date
    end_date: date
    currency: Currency = Currency.USD


class DateRangeReportMonth(BaseModel):
    year: int
    month: int
    income: Decimal
    expenses: Decimal
    savings: Decimal
    net: Decimal


class DateRangeReportDay(BaseModel):
    date: date
    income: Decimal
    expenses: Decimal
    savings: Decimal
    net: Decimal


class DateRangeReportResponse(BaseModel):
    start_date: date
    end_date: date
    currency: Currency
    total_income: Decimal
    total_expenses: Decimal
    total_savings: Decimal
    net: Decimal
    months: list[DateRangeReportMonth]
    days: list[DateRangeReportDay] = []
    expenses_by_category: dict[str, Decimal] = {}
    original_currency_totals: dict[str, dict[str, Decimal]] = {}
    exchange_totals: dict[str, dict[str, Decimal]] = {}
    conversion_reference: dict[str, str] = {}
    reference_rates: list[dict[str, object]] = []
    budget_totals: list[dict[str, str]] = []
    savings_goals: list[dict[str, str]] = []
    account_balances: list[dict[str, str]] = []


class CashflowDayItem(BaseModel):
    day: int
    date: date
    income_usd: Decimal
    expenses_usd: Decimal
    balance_usd: Decimal


class CashflowCalendarResponse(BaseModel):
    year: int
    month: int
    days: list[CashflowDayItem]


class DeleteSavingsDepositCommand(BaseModel):
    user_id: UUID


# ─────────────────────────────────────────────
# BL2 — Debt DTOs
# ─────────────────────────────────────────────


class RegisterDebtCommand(BaseModel):
    user_id: UUID
    creditor: str
    type: DebtType
    currency: Currency
    original_amount: Decimal
    interest_rate: Decimal = Decimal("0")
    description: str = ""
    due_date: date | None = None


class RegisterDebtPaymentCommand(BaseModel):
    debt_id: UUID
    user_id: UUID
    amount: Decimal
    payment_date: date
    note: str = ""


class DebtResponse(BaseModel):
    id: UUID
    user_id: UUID
    creditor: str
    type: DebtType
    currency: Currency
    original_amount: Decimal
    outstanding_balance: Decimal
    interest_rate: Decimal
    description: str
    due_date: date | None
    status: DebtStatus
    created_at: datetime
    updated_at: datetime


class DebtPaymentResponse(BaseModel):
    id: UUID
    debt_id: UUID
    amount: Decimal
    payment_date: date
    note: str
    created_at: datetime


class DebtProjectionItem(BaseModel):
    month: int
    year: int
    month_number: int
    opening_balance: Decimal
    interest_accrued: Decimal
    closing_balance: Decimal


class DebtProjectionResponse(BaseModel):
    debt_id: UUID
    creditor: str
    currency: Currency
    items: list[DebtProjectionItem]
