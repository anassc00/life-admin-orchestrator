// API types — derived from the Django Ninja OpenAPI schema at /api/v1/docs
// Run `npx openapi-typescript http://localhost:8000/api/v1/openapi.json -o lib/api/schema.ts`
// to regenerate this file when the backend changes.

// ---------- Auth ----------

export interface TokenResponse {
  token: string;
  user_id: string;
  email: string;
  full_name: string;
}

export interface UserResponse {
  user_id: string;
  email: string;
  full_name: string;
  is_admin: boolean;
}

export interface RegisterResponse extends UserResponse {
  token: string | null;
}

export interface ErrorResponse {
  detail: string;
}

// ---------- Finance: Accounts ----------

export type AccountType = "cash" | "bank" | "wallet";
export type Currency = "VES" | "USD" | "USDT";
export type IncomeCategory = "salary" | "professional_fees" | "other_payments";
export type TransactionType = "income" | "expense" | "exchange_out" | "exchange_in" | "savings" | "savings_withdrawal";

export interface AccountSummary {
  account_id: string;
  name: string;
  type: AccountType;
  supported_currencies: Currency[];
  default_currencies: Currency[];
  current_balance?: Record<string, string>;
  /** Legacy dashboard shape retained while API consumers migrate. */
  currency?: string;
  balance?: number;
  account_type?: string;
}

export interface CreateAccountInput {
  name: string;
  type: AccountType;
  supported_currencies: Currency[];
  default_currencies: Currency[];
}

// ---------- Finance: Transactions ----------

export interface Transaction {
  transaction_id: string;
  account_id: string;
  amount: number;
  currency: string;
  exchange_rate?: number | null;
  amount_usd?: number | null;
  conversion_source?: string | null;
  type: TransactionType | "exchange" | "reversal";
  description: string | null;
  notes?: string | null;
  category: string | null;
  category_id?: string | null;
  budget_plan_id?: string | null;
  planned_item_id?: string | null;
  related_transaction_id?: string | null;
  is_base_salary?: boolean;
  date: string;
}

export interface RegisterIncomeInput {
  account_id: string;
  amount: number;
  currency: Currency;
  exchange_rate?: number;
  category: IncomeCategory;
  is_base_salary: boolean;
  date: string;
  notes?: string;
  budget_plan_id?: string;
}

export interface RegisterExpenseInput {
  account_id: string;
  category_name: string;
  category_id?: string;
  amount: number;
  currency: Currency;
  exchange_rate?: number;
  date: string;
  description?: string;
  notes?: string;
  budget_plan_id?: string;
  planned_item_id?: string;
  savings_entry_id?: string;
}

export interface RegisterExchangeInput {
  source_account_id: string;
  dest_account_id: string;
  amount_out: number;
  currency_out: Currency;
  amount_in: number;
  currency_in: Currency;
  exchange_rate?: number;
  date: string;
  notes?: string;
}

// ---------- Finance: Categories ----------

export interface Category {
  category_id: string;
  name: string;
  parent_category_id: string | null;
  is_fixed_expense: boolean;
  default_amount_usd: number;
}

// ---------- Finance: Dashboard ----------

export interface FinanceDashboard {
  net_worth_usd: number;
  accounts: Array<{ account_id: string; name: string; type: string; balances: Record<string, string>; usd_equivalent: number }>;
  monthly_summary: {
    year: number;
    month: number;
    total_income_usd: number;
    total_expenses_usd: number;
    total_savings_usd: number;
    budget_usd: number;
    balance_usd: number;
    has_data: boolean;
    period_start_date?: string | null;
    period_end_date?: string | null;
  };
  budget_status: {
    plan_id: string;
    year: number;
    month: number;
    budget_usd: number;
    total_planned_usd: number;
    total_actual_usd: number;
    pct_executed: number;
    over_budget_categories: number;
    available_funds_usd: number;
    planned_residual_usd: number;
    funded_residual_usd: number;
    budget_residual_usd: number;
    unbudgeted_expenses_usd: number;
  } | null;
  savings_overview: SavingsDashboard;
  conversion_reference: Array<{
    source: string;
    currency_pair: string;
    rate: number;
    fetched_at: string;
  }>;
  generated_at: string;
  upcoming_invoices: Array<{
    invoice_id: string;
    vendor: string;
    amount: number;
    currency: string;
    due_date: string;
    days_until_due: number;
    is_overdue: boolean;
  }>;
}

// ---------- Finance: Savings ----------

export interface SavingsGoal {
  goal_id: string;
  motive: string;
  target_amount_usd: number;
  expected_monthly_contribution: number;
  is_completed: boolean;
}

export interface SavingsGoalSummary {
  goal_id: string;
  motive: string;
  target_amount_usd: number;
  deposited_usd: number;
  expected_monthly_contribution: number;
  is_completed: boolean;
}

export interface SavingsDashboardGoal {
  expected_monthly_contribution: number;
  goal_id: string;
  motive: string;
  target_amount_usd: number;
  deposited_usd: number;
  deposited_this_month_usd: number;
  progress_pct: number;
  is_completed: boolean;
  deadline: string | null;
  priority: number;
}

export interface SavingsDashboard {
  year: number;
  month: number;
  saved_this_month_usd: number;
  savings_rate_pct: number;
  active_goals_count: number;
  completed_goals_count: number;
  goals: SavingsDashboardGoal[];
}

export interface CreateSavingsGoalInput {
  motive: string;
  target_amount_usd: number;
  expected_monthly_contribution: number;
}

export interface DepositToSavingsInput {
  goal_id: string;
  account_id: string;
  amount: number;
  currency: Currency;
  date: string;
  notes?: string;
  budget_plan_id?: string;
  planned_item_id?: string;
}

export interface UseSavingsForExpenseInput {
  goal_id: string;
  account_id: string;
  category_name: string;
  amount: number;
  currency: Currency;
  date: string;
  description?: string;
  notes?: string;
}

// ---------- Finance: Reports ----------

export interface AnnualReportMonth {
  month: number;
  income_usd: number;
  expenses_usd: number;
  savings_usd: number;
  balance_usd: number;
}

export interface AnnualReport {
  year: number;
  months: AnnualReportMonth[];
  total_income_usd: number;
  total_expenses_usd: number;
  total_savings_usd: number;
  peak_expense_month: number | null;
  peak_savings_month: number | null;
  dominant_category_by_quarter: Record<string, string | null>;
}

export interface DateRangeReportMonth {
  year: number;
  month: number;
  income: number;
  expenses: number;
  savings: number;
  net: number;
}

export interface DateRangeReportDay {
  date: string;
  income: number;
  expenses: number;
  savings: number;
  net: number;
}

export interface DateRangeReport {
  start_date: string;
  end_date: string;
  currency: Currency;
  total_income: number;
  total_expenses: number;
  total_savings: number;
  net: number;
  months: DateRangeReportMonth[];
  days: DateRangeReportDay[];
  expenses_by_category: Record<string, number>;
  original_currency_totals: Record<string, { income: number; expenses: number; savings: number }>;
  exchange_totals: Record<string, { outgoing: number; incoming: number }>;
  conversion_reference: Record<string, string>;
  reference_rates: Array<{ source: string; pair: string; rate: string | null; observed_at: string; status?: string; error?: string | null }>;
  budget_totals: Array<{ plan_id: string; period: string; planned_usd: number; actual_usd: number; residual_usd: number }>;
  savings_goals: Array<{ goal_id: string; motive: string; target_usd: number; contributed_usd: number; remaining_usd: number }>;
  account_balances: Array<{ account_id: string; name: string; currency: string; amount: number; equivalent: number }>;
}

export type BudgetPeriodType = "monthly" | "biweekly";
export type BudgetFundingSource = "income" | "savings" | "reserve" | "other";

export interface BudgetFundingAllocation {
  allocation_id: string;
  plan_id: string;
  amount_usd: number;
  source: BudgetFundingSource;
  note: string | null;
}

export interface BudgetPlanItem {
  item_id: string;
  category_id: string | null;
  savings_goal_id?: string | null;
  category_name: string | null;
  planned_usd: number;
  actual_usd: number;
  deviation_usd: number;
  deviation_pct: number;
  over_budget: boolean;
  notes?: string | null;
}

export interface BudgetPlanDetail {
  plan_id: string;
  year: number;
  month: number;
  budget_usd: number;
  income_usd: number | null;
  period_type: BudgetPeriodType;
  biweekly_period: number | null;
  available_funds_usd: number;
  funding_allocations: BudgetFundingAllocation[];
  total_planned_usd: number;
  total_actual_usd: number;
  planned_residual_usd: number;
  funded_residual_usd: number;
  budget_residual_usd: number;
  items: BudgetPlanItem[];
}

export interface BudgetPlanSummary {
  plan_id: string;
  user_id?: string;
  year: number;
  month: number;
  budget_usd: number;
  income_usd: number | null;
  period_type: BudgetPeriodType;
  biweekly_period: number | null;
  funding_reference_year?: number | null;
  funding_reference_month?: number | null;
  total_actual_usd: number;
  budget_residual_usd: number;
}

// ---------- Finance: Net Worth ----------

export interface NetWorthAccount {
  account_id: string;
  name: string;
  type: string;
  balances: Record<string, string>;
  usd_equivalent: number;
}

export interface NetWorth {
  total_usd: number;
  gross_assets_usd: number;
  liabilities_usd: number;
  cash_usd: number;
  bank_usd: number;
  wallet_usd: number;
  accounts: NetWorthAccount[];
}

// ---------- Notifications ----------

export interface Notification {
  id: string;
  type: string;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
  data: Record<string, unknown>;
}

// ---------- Market Rates ----------

export interface MarketRate {
  source: string;
  currency_pair: string;
  rate: number | null;
  fetched_at: string;
  status: "success" | "error";
  error: string | null;
}
