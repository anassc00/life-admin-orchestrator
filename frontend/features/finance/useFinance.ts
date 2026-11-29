import { useFocusEffect } from "expo-router";
/**
 * Finance feature hooks — data fetching for accounts, transactions, dashboard,
 * savings, and reports. Each hook manages its own loading/error state; replace
 * with React Query or SWR for caching and revalidation in a larger app.
 */
import { useState, useEffect, useCallback } from "react";

import {
  getAccounts,
  getAnnualReport,
  getCategories,
  getDashboard,
  getSavingsDashboard,
  getSavingsGoals,
  getTransactions,
} from "@/lib/api/client";
import type {
  AccountSummary,
  AnnualReport,
  Category,
  FinanceDashboard,
  SavingsDashboard,
  SavingsGoal,
  Transaction,
} from "@/lib/api/types";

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
      setError(err instanceof Error ? err.message : "No se pudieron cargar las cuentas");
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));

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

export function useTransactions(limit = 30) {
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

// ---------- Categories ----------

export function useCategories() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setCategories(await getCategories());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load categories");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  return { categories, loading, error, refresh };
}

// ---------- Savings ----------

export function useSavingsDashboard() {
  const [savingsDashboard, setSavingsDashboard] = useState<SavingsDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setSavingsDashboard(await getSavingsDashboard());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load savings");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  return { savingsDashboard, loading, error, refresh };
}

export function useSavingsGoals() {
  const [goals, setGoals] = useState<SavingsGoal[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setGoals(await getSavingsGoals());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load savings goals");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  return { goals, loading, error, refresh };
}

// ---------- Annual Report ----------

export function useAnnualReport(year: number) {
  const [report, setReport] = useState<AnnualReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setReport(await getAnnualReport(year));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load report");
    } finally {
      setLoading(false);
    }
  }, [year]);

  useEffect(() => { refresh(); }, [refresh]);

  return { report, loading, error, refresh };
}
