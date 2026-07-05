// API types — derived from the Django Ninja OpenAPI schema at /api/v1/docs
// Run `npx openapi-typescript http://localhost:8000/api/v1/openapi.json -o lib/api/schema.ts`
// to regenerate this file when the backend changes.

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

export interface ErrorResponse {
  detail: string;
}

export interface AccountSummary {
  account_id: string;
  name: string;
  currency: string;
  balance: number;
  account_type: string;
}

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

export interface Notification {
  notification_id: string;
  type: string;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

export interface FinanceDashboard {
  total_balance_usd: number;
  income_this_month_usd: number;
  expenses_this_month_usd: number;
  savings_this_month_usd: number;
  accounts: AccountSummary[];
}
