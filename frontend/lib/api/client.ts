/**
 * Typed API client for the Life Admin backend.
 *
 * All requests go to /api/v1/ (CP2 stable contract) and include the
 * bearer token from secure storage (CP1).
 */
import { Platform } from "react-native";
import * as SecureStore from "expo-secure-store";

import { API_V1 } from "@/constants/config";
import type {
  AccountSummary,
  AnnualReport,
  DateRangeReport,
  Currency,
  BudgetPlanDetail,
  BudgetPlanSummary,
  BudgetPeriodType,
  BudgetFundingAllocation,
  BudgetFundingSource,
  Category,
  CreateAccountInput,
  CreateSavingsGoalInput,
  DepositToSavingsInput,
  FinanceDashboard,
  MarketRate,
  NetWorth,
  Notification,
  RegisterExchangeInput,
  RegisterExpenseInput,
  RegisterIncomeInput,
  RegisterResponse,
  SavingsDashboard,
  SavingsGoal,
  TokenResponse,
  Transaction,
  UseSavingsForExpenseInput,
  UserResponse,
} from "./types";

const TOKEN_KEY = "api_token";

// ---------- Token helpers ----------

export async function saveToken(token: string): Promise<void> {
  if (Platform.OS === "web") {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    await SecureStore.setItemAsync(TOKEN_KEY, token);
  }
}

export async function getToken(): Promise<string | null> {
  if (Platform.OS === "web") {
    return localStorage.getItem(TOKEN_KEY);
  }
  return SecureStore.getItemAsync(TOKEN_KEY);
}

export async function deleteToken(): Promise<void> {
  if (Platform.OS === "web") {
    localStorage.removeItem(TOKEN_KEY);
  } else {
    await SecureStore.deleteItemAsync(TOKEN_KEY);
  }
}

// ---------- Core fetch wrapper ----------

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<{ data: T; status: number }> {
  const token = await getToken();
  const headers: HeadersInit = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  let res: Response;
  try { res = await fetch(`${API_V1}${path}`, { ...options, headers }); }
  catch { throw new APIError("No se pudo conectar con el servidor. Revisa la conexión e intenta de nuevo.", 0); }
  const json = await res.json().catch(() => null);

  if (!res.ok) {
    const detail = json?.detail;
    const err = typeof detail === "string" ? detail : res.status === 422
      ? "Revisa los datos del formulario: hay campos incompletos o inválidos."
      : res.status === 401 ? "Tu sesión venció. Inicia sesión de nuevo."
      : "No se pudo completar la operación. Intenta de nuevo.";
    throw new APIError(err, res.status);
  }

  return { data: json as T, status: res.status };
}

export class APIError extends Error {
  constructor(
    message: string,
    public readonly status: number
  ) {
    super(message);
    this.name = "APIError";
  }
}

// ---------- Auth ----------

export async function register(
  alias: string,
  email: string,
  password: string
): Promise<UserResponse> {
  const { data } = await request<RegisterResponse>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ alias, email, password, issue_token: true }),
  });
  const { token, ...user } = data;
  if (!token) {
    throw new Error("La cuenta se creó, pero no se recibió la sesión. Inicia sesión para continuar.");
  }
  await saveToken(token);
  return user;
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  const { data } = await request<TokenResponse>("/auth/token", {
    method: "POST",
    body: JSON.stringify({ email, password, name: "mobile" }),
  });
  await saveToken(data.token);
  return data;
}

export async function logout(): Promise<void> {
  try {
    await request("/auth/token", { method: "DELETE" });
  } finally {
    await deleteToken();
  }
}

export async function getMe(): Promise<UserResponse> {
  const { data } = await request<UserResponse>("/auth/me");
  return data;
}

// ---------- Finance: Accounts ----------

export async function getAccounts(): Promise<AccountSummary[]> {
  const { data } = await request<AccountSummary[]>("/finance/accounts");
  return data;
}

export async function refreshAccountBalances(): Promise<AccountSummary[]> {
  const { data } = await request<AccountSummary[]>("/finance/accounts/refresh-balances", {
    method: "POST",
  });
  return data;
}

export async function createAccount(input: CreateAccountInput): Promise<{ account_id: string }> {
  const { data } = await request<{ account_id: string }>("/finance/accounts", {
    method: "POST",
    body: JSON.stringify(input),
  });
  return data;
}

export async function deleteAccount(account_id: string): Promise<void> {
  await request(`/finance/accounts/${account_id}`, { method: "DELETE" });
}

export async function deleteBudgetPlan(planId: string): Promise<void> {
  await request(`/finance/budget/${planId}`, { method: "DELETE" });
}

// ---------- Finance: Transactions ----------

export async function getTransactions(params?: {
  limit?: number;
  offset?: number;
  year?: number;
  month?: number;
}): Promise<Transaction[]> {
  const qs = params
    ? "?" + new URLSearchParams(params as Record<string, string>).toString()
    : "";
  const { data } = await request<Transaction[]>(`/finance/transactions${qs}`);
  return data;
}

export async function registerIncome(input: RegisterIncomeInput): Promise<{ transaction_id: string }> {
  const { data } = await request<{ transaction_id: string }>("/finance/transactions/income", {
    method: "POST",
    body: JSON.stringify(input),
  });
  return data;
}

export async function registerExpense(input: RegisterExpenseInput): Promise<{ transaction_id: string }> {
  const { data } = await request<{ transaction_id: string }>("/finance/expenses/register", {
    method: "POST",
    body: JSON.stringify(input),
  });
  return data;
}

export async function registerExchange(input: RegisterExchangeInput): Promise<{ tx_out_id: string; tx_in_id: string }> {
  const { data } = await request<{ tx_out_id: string; tx_in_id: string }>(
    "/finance/transactions/exchange",
    { method: "POST", body: JSON.stringify(input) }
  );
  return data;
}

export async function editTransaction(input: {
  transaction_id: string;
  password: string;
  account_id?: string;
  budget_plan_id?: string | null;
  planned_item_id?: string | null;
  amount?: number;
  date?: string;
  notes?: string | null;
}): Promise<void> {
  await request(`/finance/transactions/${input.transaction_id}`, {
    method: "PATCH",
    body: JSON.stringify({
      password: input.password,
      ...(input.account_id !== undefined ? { account_id: input.account_id } : {}),
      ...(input.budget_plan_id !== undefined ? { budget_plan_id: input.budget_plan_id } : {}),
      ...(input.planned_item_id !== undefined ? { planned_item_id: input.planned_item_id } : {}),
      ...(input.amount !== undefined ? { amount: input.amount } : {}),
      ...(input.date !== undefined ? { date: input.date } : {}),
      ...(input.notes !== undefined ? { notes: input.notes } : {}),
    }),
  });
}

// ---------- Finance: Categories ----------

export async function getCategories(): Promise<Category[]> {
  const { data } = await request<Category[]>("/finance/categories");
  return data;
}

export async function createExpenseCategory(input: {
  name: string;
  parent_category_id?: string;
  is_fixed_expense?: boolean;
  default_amount_usd?: number;
}): Promise<Category> {
  const { data } = await request<Category>("/finance/categories", {
    method: "POST",
    body: JSON.stringify(input),
  });
  return data;
}

export async function deleteExpenseCategory(categoryId: string): Promise<void> {
  await request<void>(`/finance/categories/${categoryId}`, { method: "DELETE" });
}

// ---------- Finance: Dashboard ----------

export async function getDashboard(startDate?: string, endDate?: string): Promise<FinanceDashboard> {
  const params = new URLSearchParams();
  if (startDate) params.set("start_date", startDate);
  if (endDate) params.set("end_date", endDate);
  const query = params.toString();
  const { data } = await request<FinanceDashboard>(`/finance/dashboard${query ? `?${query}` : ""}`);
  return data;
}

export async function getNetWorth(): Promise<NetWorth> {
  const { data } = await request<NetWorth>("/finance/net-worth");
  return data;
}

// ---------- Finance: Savings ----------

export async function getSavingsDashboard(): Promise<SavingsDashboard> {
  const { data } = await request<SavingsDashboard>("/finance/savings/dashboard");
  return data;
}

export async function getSavingsGoals(): Promise<SavingsGoal[]> {
  const { data } = await request<SavingsGoal[]>("/finance/savings/goals");
  return data;
}

export async function createSavingsGoal(input: CreateSavingsGoalInput): Promise<{ goal_id: string }> {
  const { data } = await request<{ goal_id: string }>("/finance/savings/goals", {
    method: "POST",
    body: JSON.stringify(input),
  });
  return data;
}

export async function depositToSavings(input: DepositToSavingsInput): Promise<{ deposit_id: string }> {
  const { data } = await request<{ deposit_id: string }>("/finance/savings/deposits", {
    method: "POST",
    body: JSON.stringify(input),
  });
  return data;
}

export async function withdrawFromSavings(input: DepositToSavingsInput): Promise<{ deposit_id: string }> {
  const { data } = await request<{ deposit_id: string }>("/finance/savings/withdrawals", {
    method: "POST",
    body: JSON.stringify(input),
  });
  return data;
}

export async function useSavingsForExpense(input: UseSavingsForExpenseInput): Promise<{ transaction_id: string }> {
  const { data } = await request<{ transaction_id: string }>("/finance/savings/goals/use-for-expense", {
    method: "POST",
    body: JSON.stringify(input),
  });
  return data;
}

// ---------- Finance: Reports ----------

export async function getAnnualReport(year: number): Promise<AnnualReport> {
  const { data } = await request<AnnualReport>(`/finance/reports/annual?year=${year}`);
  return data;
}

export async function getDateRangeReport(
  startDate: string,
  endDate: string,
  currency: Currency = "USD",
): Promise<DateRangeReport> {
  const params = new URLSearchParams({ start_date: startDate, end_date: endDate, currency });
  const { data } = await request<DateRangeReport>(`/finance/reports/range?${params.toString()}`);
  return data;
}

export async function getBudgetPlan(
  year: number,
  month: number,
  periodType: BudgetPeriodType = "monthly",
  biweeklyPeriod?: 1 | 2,
): Promise<BudgetPlanDetail> {
  const params = new URLSearchParams({ year: String(year), month: String(month), period_type: periodType });
  if (biweeklyPeriod) params.set("biweekly_period", String(biweeklyPeriod));
  const { data } = await request<BudgetPlanDetail>(`/finance/budget?${params.toString()}`);
  return data;
}

export async function getBudgetPlans(): Promise<BudgetPlanSummary[]> {
  const { data } = await request<BudgetPlanSummary[]>("/finance/budget/plans");
  return data;
}

export async function updateBudgetPlan(planId: string, budgetUsd: number): Promise<void> {
  await request(`/finance/budget/${planId}`, {
    method: "PATCH",
    body: JSON.stringify({ budget_usd: budgetUsd }),
  });
}

export async function deleteBudgetItem(planId: string, itemId: string): Promise<void> {
  await request(`/finance/budget/${planId}/planned-items/${itemId}`, { method: "DELETE" });
}

export async function createBudgetPlan(input: {
  year: number;
  month: number;
  budget_usd: number;
  period_type?: BudgetPeriodType;
  biweekly_period?: 1 | 2;
  funding_reference_year?: number;
  funding_reference_month?: number;
}): Promise<{ plan_id: string }> {
  const { data } = await request<{ plan_id: string }>("/finance/budget", { method: "POST", body: JSON.stringify(input) });
  return data;
}

export async function addBudgetFunding(planId: string, amountUsd: number, source: BudgetFundingSource, note?: string): Promise<BudgetFundingAllocation> {
  const { data } = await request<BudgetFundingAllocation>(`/finance/budget/${planId}/funding`, {
    method: "POST", body: JSON.stringify({ amount_usd: amountUsd, source, note }),
  });
  return data;
}

export async function updateBudgetFunding(
  planId: string,
  allocationId: string,
  amountUsd: number,
  source: BudgetFundingSource,
  note?: string,
): Promise<BudgetFundingAllocation> {
  const { data } = await request<BudgetFundingAllocation>(
    `/finance/budget/${planId}/funding/${allocationId}`,
    { method: "PUT", body: JSON.stringify({ amount_usd: amountUsd, source, note }) },
  );
  return data;
}

export async function deleteBudgetFunding(planId: string, allocationId: string): Promise<void> {
  await request(`/finance/budget/${planId}/funding/${allocationId}`, { method: "DELETE" });
}

// ---------- Finance: Market Rates ----------

export async function getMarketRates(): Promise<MarketRate[]> {
  const { data } = await request<MarketRate[]>("/finance/market-rates/latest");
  return data;
}

// ---------- Notifications ----------

export async function getNotifications(): Promise<{ notifications: Notification[]; unread_count: number }> {
  const { data } = await request<{ notifications: Notification[]; unread_count: number }>("/notifications");
  return data;
}

export async function registerPushToken(token: string, platform: string): Promise<void> {
  await request("/notifications/push-tokens", {
    method: "POST",
    body: JSON.stringify({ token, platform }),
  });
}

export async function unregisterPushToken(token: string, platform: string): Promise<void> {
  await request("/notifications/push-tokens", {
    method: "DELETE",
    body: JSON.stringify({ token, platform }),
  });
}

export async function markNotificationRead(id: string): Promise<void> {
  await request(`/notifications/${id}/read`, { method: "POST" });
}

export async function markAllNotificationsRead(): Promise<void> {
  await request("/notifications/read-all", { method: "POST" });
}

export async function setBudgetItem(planId: string, categoryId: string | null, amount: number, notes?: string, savingsGoalId?: string | null): Promise<void> {
  await request(`/finance/budget/${planId}/items`, {
    method: "POST", body: JSON.stringify({ category_id: categoryId, savings_goal_id: savingsGoalId, planned_amount_usd: amount, notes: notes || undefined }),
  });
}

export async function moveBudgetItem(planId: string, itemId: string, destinationPlanId: string): Promise<void> {
  await request(`/finance/budget/${planId}/items/${itemId}/move`, {
    method: "POST",
    body: JSON.stringify({ destination_plan_id: destinationPlanId }),
  });
}
