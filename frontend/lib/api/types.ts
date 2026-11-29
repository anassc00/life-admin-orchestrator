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
export type Currency = "VES" | "USD" | "USDT" | "MXN";
export type IncomeCategory = "salary" | "professional_fees" | "other_payments";
export type TransactionType = "income" | "expense" | "exchange_out" | "exchange_in" | "savings";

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
  type: "income" | "expense" | "exchange" | "reversal";
  description: string | null;
  category: string | null;
  date: string;
}

export interface RegisterIncomeInput {
  account_id: string;
  amount: number;
  currency: Currency;
  exchange_rate: number;
  category: IncomeCategory;
  is_base_salary: boolean;
  date: string;
  notes?: string;
}

export interface RegisterExpenseInput {
  account_id: string;
  category_name: string;
  amount: number;
  currency: Currency;
  exchange_rate: number;
  date: string;
  description?: string;
}

export interface RegisterExchangeInput {
  source_account_id: string;
  dest_account_id: string;
  amount_out: number;
  currency_out: Currency;
  amount_in: number;
  currency_in: Currency;
  exchange_rate: number;
  date: string;
  notes?: string;
}

// ---------- Finance: Categories ----------

export interface Category {
  category_id: string;
  name: string;
  is_fixed_expense: boolean;
  default_amount_usd: number;
}

// ---------- Finance: Dashboard ----------

export interface FinanceDashboard {
  total_balance_usd: number;
  income_this_month_usd: number;
  expenses_this_month_usd: number;
  savings_this_month_usd: number;
  accounts: AccountSummary[];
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
  notification_id: string;
  type: string;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

// ---------- Market Rates ----------

export interface MarketRate {
  source: string;
  currency: string;
  rate: number;
  created_at: string;
}
