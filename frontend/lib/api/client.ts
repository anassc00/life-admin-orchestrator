/**
 * Typed API client for the Life Admin backend.
 *
 * All requests go to /api/v1/ (CP2 stable contract) and include the
 * bearer token from secure storage (CP1).
 */
import * as SecureStore from "expo-secure-store";

import { API_V1 } from "@/constants/config";
import type {
  AccountSummary,
  ErrorResponse,
  FinanceDashboard,
  Notification,
  TokenResponse,
  Transaction,
  UserResponse,
} from "./types";

const TOKEN_KEY = "api_token";

// ---------- Token helpers ----------

export async function saveToken(token: string): Promise<void> {
  await SecureStore.setItemAsync(TOKEN_KEY, token);
}

export async function getToken(): Promise<string | null> {
  return SecureStore.getItemAsync(TOKEN_KEY);
}

export async function deleteToken(): Promise<void> {
  await SecureStore.deleteItemAsync(TOKEN_KEY);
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

  const res = await fetch(`${API_V1}${path}`, { ...options, headers });
  const json = await res.json().catch(() => null);

  if (!res.ok) {
    const err = (json as ErrorResponse | null)?.detail ?? `HTTP ${res.status}`;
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

// ---------- Finance ----------

export async function getAccounts(): Promise<AccountSummary[]> {
  const { data } = await request<AccountSummary[]>("/finance/accounts");
  return data;
}

export async function getTransactions(params?: {
  limit?: number;
  offset?: number;
}): Promise<Transaction[]> {
  const qs = params ? "?" + new URLSearchParams(params as Record<string, string>).toString() : "";
  const { data } = await request<Transaction[]>(`/finance/transactions${qs}`);
  return data;
}

export async function getDashboard(): Promise<FinanceDashboard> {
  const { data } = await request<FinanceDashboard>("/finance/dashboard");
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
