import { label } from "@/lib/labels";
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import { useDashboard } from "@/features/finance/useFinance";
import { useMemo, useState } from "react";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";

function fmt(usd: number | undefined | null) {
  return `$${Number(usd ?? 0).toLocaleString("es-VE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function fmtSummary(usd: number | undefined | null, hasData: boolean) {
  return hasData ? fmt(usd) : "Sin datos";
}

function fmtAccountAmount(amount: string | number | undefined, currency: string) {
  return `${Number(amount ?? 0).toLocaleString("es-VE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${currency}`;
}

function formatRateDate(value?: string) {
  if (!value) return "";
  return new Date(value).toLocaleString("es-VE", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

function periodShortLabel(start?: string | null, end?: string | null) {
  if (!start || !end) return "Período";
  const format = (value: string) => new Date(`${value}T12:00:00`).toLocaleDateString("es-VE", { day: "2-digit", month: "short" });
  return `${format(start)}–${format(end)}`;
}

function budgetProgress(status: NonNullable<FinanceDashboard["budget_status"]>) {
  if (status.total_planned_usd <= 0) return 0;
  return Math.min(100, Math.max(0, Number(status.pct_executed)));
}

function periodLabel(start?: string | null, end?: string | null) {
  if (!start || !end) return "Resumen del período";
  const format = (value: string) => new Date(`${value}T12:00:00`).toLocaleDateString("es-VE", {
    day: "2-digit",
    month: "long",
  });
  return `Período activo: ${format(start)} al ${format(end)}`;
}

type DashboardPeriod = "current" | "today" | "week" | "month" | "custom";

function isoDate(date: Date) {
  return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, "0"), String(date.getDate()).padStart(2, "0")].join("-");
}

function getPeriodDates(period: DashboardPeriod, customStart: string, customEnd: string) {
  const today = new Date();
  if (period === "today") return { start: isoDate(today), end: isoDate(today) };
  if (period === "week") {
    const start = new Date(today);
    const day = start.getDay() || 7;
    start.setDate(start.getDate() - day + 1);
    const end = new Date(start);
    end.setDate(start.getDate() + 6);
    return { start: isoDate(start), end: isoDate(end) };
  }
  if (period === "month") {
    return {
      start: isoDate(new Date(today.getFullYear(), today.getMonth(), 1)),
      end: isoDate(new Date(today.getFullYear(), today.getMonth() + 1, 0)),
    };
  }
  if (period === "custom") return { start: customStart, end: customEnd };
  const startDay = today.getDate() <= 15 ? 1 : 16;
  return {
    start: isoDate(new Date(today.getFullYear(), today.getMonth(), startDay)),
    end: isoDate(new Date(today.getFullYear(), today.getMonth() + 1, today.getDate() <= 15 ? 15 : 0)),
  };
}

function StatCard({
  label,
  value,
  context,
  accent,
}: {
  label: string;
  value: string;
  context?: string;
  accent?: string;
}) {
  return (
    <View style={styles.statCard}>
      <Text style={styles.statLabel}>{label}</Text>
      <Text style={[styles.statValue, accent ? { color: accent } : {}]}>{value}</Text>
      {context && <Text style={styles.statContext}>{context}</Text>}
    </View>
  );
}

function MiniBars({ items, emptyLabel }: { items: Array<{ label: string; value: number; color: string }>; emptyLabel: string }) {
  const max = Math.max(...items.map((item) => item.value), 0);
  if (max <= 0) return <Text style={styles.emptyText}>{emptyLabel}</Text>;
  return <View style={styles.chartRow}>{items.map((item) => <View key={item.label} style={styles.chartItem}><View style={styles.chartTrack}><View style={[styles.chartBar, { height: `${Math.max(8, item.value / max * 100)}%`, backgroundColor: item.color }]} /></View><Text style={styles.chartValue}>{fmt(item.value)}</Text><Text style={styles.chartLabel}>{item.label}</Text></View>)}</View>;
}

export default function DashboardScreen() {
  const [period, setPeriod] = useState<DashboardPeriod>("current");
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");
  const dates = useMemo(() => getPeriodDates(period, customStart, customEnd), [period, customStart, customEnd]);
  const hasCustomDates = period !== "custom" || Boolean(customStart && customEnd);
  const { dashboard, loading, error, refresh } = useDashboard(hasCustomDates ? dates.start : undefined, hasCustomDates ? dates.end : undefined);

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={c.primaryLight} size="large" />
        <Text style={styles.loadingText}>Cargando tu resumen financiero…</Text>
      </View>
    );
  }

  if (error || !dashboard) {
    return (
      <View style={styles.center}>
        <Text style={styles.errorText}>{error ?? "No se pudo cargar el inicio"}</Text>
        <Pressable style={styles.retryButton} onPress={() => void refresh()}><Text style={styles.retryText}>Reintentar</Text></Pressable>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={loading} onRefresh={() => void refresh()} tintColor={c.primaryLight} colors={[c.primaryLight]} />}>
      <Text style={styles.heading}>Inicio</Text>
      <View style={styles.periodSelector}>
        {([ ["current", "Actual"], ["today", "Hoy"], ["week", "Semana"], ["month", "Mes"], ["custom", "Personalizado"] ] as const).map(([value, text]) => (
          <Pressable key={value} style={[styles.periodChip, period === value && styles.periodChipActive]} onPress={() => setPeriod(value)}>
            <Text style={styles.periodChipText}>{text}</Text>
          </Pressable>
        ))}
      </View>
      {period === "custom" && <View style={styles.customDates}><TextInput style={styles.dateInput} value={customStart} onChangeText={setCustomStart} placeholder="Desde AAAA-MM-DD" placeholderTextColor={c.textMuted} /><TextInput style={styles.dateInput} value={customEnd} onChangeText={setCustomEnd} placeholder="Hasta AAAA-MM-DD" placeholderTextColor={c.textMuted} /></View>}

      <Text style={styles.sectionTitle}>Estado actual</Text>
      <Text style={styles.sectionHint}>Dinero disponible ahora en tus cuentas.</Text>
      <View style={styles.netWorthCard}>
        <Text style={styles.netWorthLabel}>Patrimonio neto</Text>
        <Text style={styles.netWorthValue}>{fmt(dashboard.net_worth_usd)}</Text>
        <Text style={styles.rateMuted}>USD/USDT 1:1 · VES convertido con BCV</Text>
        {dashboard.conversion_reference?.find((rate) => rate.currency_pair === "USD/VES") && <Text style={styles.rateMuted}>Tasa BCV: {Number(dashboard.conversion_reference.find((rate) => rate.currency_pair === "USD/VES")?.rate).toLocaleString("es-VE", { maximumFractionDigits: 4 })} · actualizada {formatRateDate(dashboard.conversion_reference.find((rate) => rate.currency_pair === "USD/VES")?.fetched_at)}</Text>}
      </View>

      <Text style={styles.sectionTitle}>Resumen del período</Text>
      <Text style={styles.sectionHint}>{periodLabel(dashboard.monthly_summary.period_start_date, dashboard.monthly_summary.period_end_date)}</Text>

      {/* Active financial period stats */}
      <View style={styles.statsRow}>
        <StatCard label="Ingresos" context={periodShortLabel(dashboard.monthly_summary.period_start_date, dashboard.monthly_summary.period_end_date)} value={fmtSummary(dashboard.monthly_summary.total_income_usd, dashboard.monthly_summary.has_data)} accent={c.income} />
        <StatCard label="Gastos" context={periodShortLabel(dashboard.monthly_summary.period_start_date, dashboard.monthly_summary.period_end_date)} value={fmtSummary(dashboard.monthly_summary.total_expenses_usd, dashboard.monthly_summary.has_data)} accent={c.expense} />
      </View>

      <View style={styles.statsRow}>
        <StatCard label="Ahorros" context={periodShortLabel(dashboard.monthly_summary.period_start_date, dashboard.monthly_summary.period_end_date)} value={fmtSummary(dashboard.monthly_summary.total_savings_usd, dashboard.monthly_summary.has_data)} accent={c.savings} />
        <StatCard label="Saldo" context={periodShortLabel(dashboard.monthly_summary.period_start_date, dashboard.monthly_summary.period_end_date)} value={fmtSummary(dashboard.monthly_summary.balance_usd, dashboard.monthly_summary.has_data)} />
      </View>

      <View style={styles.chartCard}><Text style={styles.chartTitle}>Flujo del período</Text><MiniBars emptyLabel="Sin movimientos para graficar" items={[{ label: "Ingresos", value: Number(dashboard.monthly_summary.total_income_usd), color: c.income }, { label: "Gastos", value: Number(dashboard.monthly_summary.total_expenses_usd), color: c.expense }, { label: "Ahorros", value: Number(dashboard.monthly_summary.total_savings_usd), color: c.savings }]} /></View>

      {dashboard.budget_status && (
        <View style={styles.budgetCard}>
          <View style={styles.budgetHeader}>
            <View><Text style={styles.budgetTitle}>Presupuesto activo</Text><Text style={styles.budgetSubtitle}>Seguimiento del período seleccionado</Text></View>
            <Text style={[styles.budgetPercent, { color: dashboard.budget_status.over_budget_categories > 0 ? c.expense : c.primaryLight }]}>{Number(dashboard.budget_status.pct_executed).toFixed(1)}%</Text>
          </View>
          <View style={styles.progressTrack}><View style={[styles.progressFill, { width: `${budgetProgress(dashboard.budget_status)}%`, backgroundColor: dashboard.budget_status.over_budget_categories > 0 ? c.expense : c.primaryLight }]} /></View>
          <View style={styles.budgetGrid}>
            <View style={styles.budgetMetric}><Text style={styles.budgetMetricLabel}>Disponible</Text><Text style={styles.budgetMetricValue}>{fmt(dashboard.budget_status.available_funds_usd)}</Text></View>
            <View style={styles.budgetMetric}><Text style={styles.budgetMetricLabel}>Planificado</Text><Text style={styles.budgetMetricValue}>{fmt(dashboard.budget_status.total_planned_usd)}</Text></View>
            <View style={styles.budgetMetric}><Text style={styles.budgetMetricLabel}>Gastado</Text><Text style={[styles.budgetMetricValue, { color: c.expense }]}>{fmt(dashboard.budget_status.total_actual_usd)}</Text></View>
            <View style={styles.budgetMetric}><Text style={styles.budgetMetricLabel}>Sobrante</Text><Text style={[styles.budgetMetricValue, { color: dashboard.budget_status.budget_residual_usd < 0 ? c.expense : c.primaryLight }]}>{fmt(dashboard.budget_status.budget_residual_usd)}</Text></View>
          </View>
          <Text style={styles.budgetFootnote}>{fmt(dashboard.budget_status.unbudgeted_expenses_usd)} sin presupuesto · {dashboard.budget_status.over_budget_categories} categorías excedidas</Text>
          <View style={styles.budgetChart}><Text style={styles.chartTitle}>Planificado vs. gastado</Text><MiniBars emptyLabel="Sin partidas para graficar" items={[{ label: "Planificado", value: Number(dashboard.budget_status.total_planned_usd), color: c.exchange }, { label: "Gastado", value: Number(dashboard.budget_status.total_actual_usd), color: c.expense }]} /></View>
        </View>
      )}
      {/* Account list */}
      <Text style={styles.sectionTitle}>Cuentas</Text>
      <Text style={styles.sectionHint}>Saldo consultado {formatRateDate(dashboard.generated_at)}</Text>
      {(dashboard.accounts ?? []).map((account) => (
        <View key={account.account_id} style={styles.accountRow}>
          <View>
            <Text style={styles.accountName}>{account.name}</Text>
            <Text style={styles.accountType}>{label(account.type)} · {Object.entries(account.balances).map(([currency, amount]) => fmtAccountAmount(amount, currency)).join(" · ")}</Text>
          </View>
          <Text style={styles.accountBalance}>{fmt(account.usd_equivalent)}</Text>
        </View>
      ))}
      {(dashboard.accounts ?? []).length === 0 && <Text style={styles.emptyText}>Sin cuentas registradas.</Text>}
      {dashboard.upcoming_invoices.length > 0 && (
        <>
          <Text style={styles.sectionTitle}>Próximas facturas</Text>
          {dashboard.upcoming_invoices.map((invoice) => (
            <View key={invoice.invoice_id} style={styles.accountRow}>
              <View><Text style={styles.accountName}>{invoice.vendor}</Text><Text style={styles.accountType}>{invoice.due_date}</Text></View>
              <Text style={[styles.accountBalance, invoice.is_overdue && { color: c.expense }]}>{Number(invoice.amount).toFixed(2)} {invoice.currency}</Text>
            </View>
          ))}
        </>
      )}
      <Text style={styles.sectionTitle}>Metas de ahorro</Text>
      {dashboard.savings_overview.goals.slice(0, 3).map((goal) => (
        <View key={goal.goal_id} style={styles.accountRow}>
          <Text style={styles.accountName}>{goal.motive}</Text>
          <Text style={styles.accountBalance}>{Number(goal.progress_pct).toFixed(0)}%</Text>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  content: { padding: 20, paddingBottom: 40 },
  center: { flex: 1, justifyContent: "center", alignItems: "center", backgroundColor: c.bg1 },
  heading: { fontSize: 24, fontWeight: "700", color: c.textWhite, marginBottom: 20 },
  periodSelector: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginBottom: 16 },
  periodChip: { backgroundColor: c.bg2, borderRadius: 18, paddingHorizontal: 12, paddingVertical: 8, borderWidth: 1, borderColor: c.border },
  periodChipActive: { backgroundColor: c.primary, borderColor: c.primary },
  periodChipText: { color: c.text, fontSize: 12, fontWeight: "600" },
  customDates: { flexDirection: "row", gap: 8, marginBottom: 16 },
  dateInput: { flex: 1, backgroundColor: c.bg2, borderRadius: 8, paddingHorizontal: 10, paddingVertical: 10, color: c.text, borderWidth: 1, borderColor: c.border, fontSize: 12 },
  netWorthCard: {
    backgroundColor: c.bg2,
    borderRadius: 16,
    padding: 20,
    alignItems: "center",
    marginBottom: 16,
    borderWidth: 1,
    borderColor: c.primaryBorder,
  },
  netWorthLabel: { color: c.primaryLight, fontSize: 13, marginBottom: 6 },
  netWorthValue: { color: c.textWhite, fontSize: 32, fontWeight: "700" },
  statsRow: { flexDirection: "row", gap: 12, marginBottom: 12 },
  statCard: {
    flex: 1,
    backgroundColor: c.bg2,
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: c.border,
  },
  statLabel: { color: c.textMuted, fontSize: 12, marginBottom: 4 },
  statValue: { color: c.textWhite, fontSize: 18, fontWeight: "700" },
  statContext: { color: c.textDim, fontSize: 10, marginTop: 4 },
  loadingText: { color: c.textMuted, marginTop: 12 },
  retryButton: { backgroundColor: c.primary, borderRadius: 8, paddingHorizontal: 18, paddingVertical: 10, marginTop: 14 },
  retryText: { color: c.onPrimary, fontWeight: "700" },
  sectionTitle: { color: c.textSoft, fontSize: 13, fontWeight: "600", marginTop: 16, marginBottom: 6, textTransform: "uppercase", letterSpacing: 0.5 },
  sectionHint: { color: c.textMuted, fontSize: 12, marginBottom: 12 },
  accountRow: {
    backgroundColor: c.bg2,
    borderRadius: 10,
    padding: 14,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
    borderWidth: 1,
    borderColor: c.border,
  },
  accountName: { color: c.text, fontWeight: "600" },
  accountType: { color: c.textMuted, fontSize: 12, marginTop: 2 },
  accountBalance: { color: c.primaryLight, fontWeight: "700" },
  emptyText: { color: c.textMuted, paddingVertical: 12 },
  rateMuted: { color: c.textDim, fontSize: 12 },
  budgetCard: { backgroundColor: c.bg2, borderRadius: 14, padding: 16, borderWidth: 1, borderColor: c.primaryBorder, marginBottom: 4 },
  budgetHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start" },
  budgetTitle: { color: c.textWhite, fontSize: 16, fontWeight: "700" },
  budgetSubtitle: { color: c.textMuted, fontSize: 11, marginTop: 3 },
  budgetPercent: { fontSize: 18, fontWeight: "800" },
  progressTrack: { height: 8, borderRadius: 8, backgroundColor: c.bg3, overflow: "hidden", marginVertical: 14 },
  progressFill: { height: "100%", borderRadius: 8 },
  budgetGrid: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  budgetMetric: { width: "47%", backgroundColor: c.surface, borderRadius: 9, padding: 10 },
  budgetMetricLabel: { color: c.textMuted, fontSize: 11, marginBottom: 4 },
  budgetMetricValue: { color: c.textWhite, fontSize: 15, fontWeight: "700" },
  budgetFootnote: { color: c.textMuted, fontSize: 11, marginTop: 12 },
  chartCard: { backgroundColor: c.bg2, borderRadius: 12, padding: 14, marginTop: 4, borderWidth: 1, borderColor: c.border },
  budgetChart: { borderTopWidth: 1, borderTopColor: c.border, marginTop: 14, paddingTop: 12 },
  chartTitle: { color: c.textSoft, fontSize: 12, fontWeight: "700", marginBottom: 10 },
  chartRow: { flexDirection: "row", alignItems: "flex-end", justifyContent: "space-around", height: 125 },
  chartItem: { flex: 1, alignItems: "center", height: "100%", justifyContent: "flex-end" },
  chartTrack: { height: 78, width: 24, justifyContent: "flex-end", backgroundColor: c.bg3, borderRadius: 6, overflow: "hidden" },
  chartBar: { width: "100%", borderRadius: 6 },
  chartValue: { color: c.text, fontSize: 10, marginTop: 5 },
  chartLabel: { color: c.textMuted, fontSize: 10, marginTop: 2 },
  errorText,
});
