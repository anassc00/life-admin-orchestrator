import { useFocusEffect } from "expo-router";
/**
 * Finance feature hooks — data fetching for accounts, transactions, dashboard,
 * savings, and reports. Each hook manages its own loading/error state; replace
 * with React Query or SWR for caching and revalidation in a larger app.
 */
import { useState, useCallback } from "react";

import {
  refreshAccountBalances,
  getAnnualReport,
  getDateRangeReport,
  getCategories,
  getDashboard,
  getSavingsDashboard,
  getSavingsGoals,
  getTransactions,
  getBudgetPlan,
  getMarketRates,
} from "@/lib/api/client";
import type {
  AccountSummary,
  AnnualReport,
  DateRangeReport,
  Category,
  FinanceDashboard,
  SavingsDashboard,
  SavingsGoal,
  Transaction,
  BudgetPlanDetail,
  BudgetPeriodType,
  MarketRate,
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
      setAccounts(await refreshAccountBalances());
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

export function useDashboard(startDate?: string, endDate?: string) {
  const [dashboard, setDashboard] = useState<FinanceDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setDashboard(await getDashboard(startDate, endDate));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar el inicio");
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate]);

  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));

  return { dashboard, loading, error, refresh };
}

// ---------- Transactions ----------

export function useTransactions(limit = 30) {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const firstPage = await getTransactions({ limit, offset: 0 });
      setTransactions(firstPage);
      setHasMore(firstPage.length === limit);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudieron cargar los movimientos");
    } finally {
      setLoading(false);
    }
  }, [limit]);

  const loadMore = useCallback(async () => {
    if (loading || loadingMore || !hasMore) return;
    setLoadingMore(true);
    try {
      const nextPage = await getTransactions({ limit, offset: transactions.length });
      setTransactions((current) => [...current, ...nextPage]);
      setHasMore(nextPage.length === limit);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudieron cargar más movimientos");
    } finally {
      setLoadingMore(false);
    }
  }, [hasMore, limit, loading, loadingMore, transactions.length]);

  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));

  return { transactions, loading, loadingMore, hasMore, error, refresh, loadMore };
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
      setError(err instanceof Error ? err.message : "No se pudieron cargar las categorías");
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));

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
      setError(err instanceof Error ? err.message : "No se pudieron cargar los ahorros");
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));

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
      setError(err instanceof Error ? err.message : "No se pudieron cargar las metas de ahorro");
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));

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
      setError(err instanceof Error ? err.message : "No se pudo cargar el informe");
    } finally {
      setLoading(false);
    }
  }, [year]);

  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));

  return { report, loading, error, refresh };
}

export function useDateRangeReport(startDate: string, endDate: string, currency: "VES" | "USD" | "USDT" = "USD") {
  const [report, setReport] = useState<DateRangeReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!startDate || !endDate) return;
    setLoading(true);
    setError(null);
    try {
      setReport(await getDateRangeReport(startDate, endDate, currency));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar el informe del período");
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, currency]);

  return { report, loading, error, refresh };
}

export function useBudgetPlan(year: number, month: number, periodType: BudgetPeriodType = "monthly", biweeklyPeriod?: 1 | 2) {
  const [plan, setPlan] = useState<BudgetPlanDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const refresh = useCallback(async () => {
    setLoading(true); setError(null);
    try { setPlan(await getBudgetPlan(year, month, periodType, biweeklyPeriod)); }
    catch (err) { setError(err instanceof Error ? err.message : "No se pudo cargar el presupuesto"); }
    finally { setLoading(false); }
  }, [year, month, periodType, biweeklyPeriod]);
  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));
  return { plan, loading, error, refresh };
}

export function useMarketRates() {
  const [rates, setRates] = useState<MarketRate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const refresh = useCallback(async () => {
    setLoading(true); setError(null);
    try { setRates(await getMarketRates()); }
    catch (err) { setError(err instanceof Error ? err.message : "No se pudieron cargar las tasas de referencia"); }
    finally { setLoading(false); }
  }, []);
  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));
  return { rates, loading, error, refresh };
}
