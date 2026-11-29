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

// ---------- Finance: Categories ----------

export async function getCategories(): Promise<Category[]> {
  const { data } = await request<Category[]>("/finance/categories");
  return data;
}

// ---------- Finance: Dashboard ----------

export async function getDashboard(): Promise<FinanceDashboard> {
  const { data } = await request<FinanceDashboard>("/finance/dashboard");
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

// ---------- Finance: Reports ----------

export async function getAnnualReport(year: number): Promise<AnnualReport> {
  const { data } = await request<AnnualReport>(`/finance/reports/annual?year=${year}`);
  return data;
}

// ---------- Finance: Market Rates ----------

export async function getMarketRates(): Promise<MarketRate[]> {
  const { data } = await request<MarketRate[]>("/finance/market-rates/latest");
  return data;
}

// ---------- Notifications ----------

export async function getNotifications(): Promise<Notification[]> {
  const { data } = await request<Notification[]>("/notifications/");
  return data;
}

export async function markNotificationRead(id: string): Promise<void> {
  await request(`/notifications/${id}/read`, { method: "POST" });
}

export async function markAllNotificationsRead(): Promise<void> {
  await request("/notifications/read-all", { method: "POST" });
}
