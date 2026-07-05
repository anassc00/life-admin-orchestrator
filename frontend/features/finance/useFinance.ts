/**
 * Finance feature hooks — data fetching for accounts, transactions, dashboard.
 * Each hook manages its own loading/error state; replace with React Query
 * or SWR for caching and revalidation in a larger app.
 */
import { useState, useEffect, useCallback } from "react";

import {
  getAccounts,
  getDashboard,
  getTransactions,
} from "@/lib/api/client";
import type { AccountSummary, FinanceDashboard, Transaction } from "@/lib/api/types";

// ---------- Accounts ----------

export function useAccounts() {
  const [accounts, setAccounts] = useState<AccountSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setAccounts(await getAccounts());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load accounts");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  return { accounts, loading, error, refresh };
}

// ---------- Dashboard ----------

export function useDashboard() {
  const [dashboard, setDashboard] = useState<FinanceDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setDashboard(await getDashboard());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  return { dashboard, loading, error, refresh };
}

// ---------- Transactions ----------

export function useTransactions(limit = 20) {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setTransactions(await getTransactions({ limit }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load transactions");
    } finally {
      setLoading(false);
    }
  }, [limit]);

  useEffect(() => { refresh(); }, [refresh]);

  return { transactions, loading, error, refresh };
}
