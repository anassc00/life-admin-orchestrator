import { label } from "@/lib/labels";
import { ActivityIndicator, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";

import { useDashboard } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";

function fmt(usd: number | undefined | null) {
  return `$${Number(usd ?? 0).toLocaleString("es-VE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function fmtAccountAmount(amount: string | number | undefined, currency: string) {
  return `${Number(amount ?? 0).toLocaleString("es-VE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${currency}`;
}

function periodLabel(start?: string | null, end?: string | null) {
  if (!start || !end) return "Resumen del período";
  const format = (value: string) => new Date(`${value}T12:00:00`).toLocaleDateString("es-VE", {
    day: "2-digit",
    month: "long",
  });
  return `Período activo: ${format(start)} al ${format(end)}`;
}

function StatCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: string;
  accent?: string;
}) {
  return (
    <View style={styles.statCard}>
      <Text style={styles.statLabel}>{label}</Text>
      <Text style={[styles.statValue, accent ? { color: accent } : {}]}>{value}</Text>
    </View>
  );
}

export default function DashboardScreen() {
  const { dashboard, loading, error, refresh } = useDashboard();

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={c.primaryLight} size="large" />
      </View>
    );
  }

  if (error || !dashboard) {
    return (
      <View style={styles.center}>
        <Text style={styles.errorText}>{error ?? "No se pudo cargar el inicio"}</Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={loading} onRefresh={() => void refresh()} tintColor={c.primaryLight} colors={[c.primaryLight]} />}>
      <Text style={styles.heading}>Inicio</Text>

      {/* Net worth */}
      <View style={styles.netWorthCard}>
        <Text style={styles.netWorthLabel}>Patrimonio neto</Text>
        <Text style={styles.netWorthValue}>{fmt(dashboard.net_worth_usd)}</Text>
      </View>

      <Text style={styles.sectionTitle}>{periodLabel(dashboard.monthly_summary.period_start_date, dashboard.monthly_summary.period_end_date)}</Text>

      {/* Active financial period stats */}
      <View style={styles.statsRow}>
        <StatCard label="Ingresos" value={fmt(dashboard.monthly_summary.total_income_usd)} accent={c.income} />
        <StatCard label="Gastos" value={fmt(dashboard.monthly_summary.total_expenses_usd)} accent={c.expense} />
      </View>

      <View style={styles.statsRow}>
        <StatCard label="Ahorros" value={fmt(dashboard.monthly_summary.total_savings_usd)} accent={c.savings} />
        <StatCard label="Saldo" value={fmt(dashboard.monthly_summary.balance_usd)} />
      </View>

      {dashboard.budget_status && (
        <View style={styles.budgetCard}>
          <Text style={styles.sectionTitle}>Presupuesto actual</Text>
          <Text style={styles.budgetText}>
            {fmt(dashboard.budget_status.total_actual_usd)} gastados de {fmt(dashboard.budget_status.total_planned_usd)} previstos
          </Text>
          <Text style={styles.rateMuted}>
            {Number(dashboard.budget_status.pct_executed).toFixed(1)}% ejecutado · {dashboard.budget_status.over_budget_categories} categorías con exceso de gasto
          </Text>
          <Text style={styles.rateMuted}>
            Fondos {fmt(dashboard.budget_status.available_funds_usd)} · Restante planificado {fmt(dashboard.budget_status.planned_residual_usd)} · Sin presupuesto {fmt(dashboard.budget_status.unbudgeted_expenses_usd)}
          </Text>
        </View>
      )}
      {/* Account list */}
      <Text style={styles.sectionTitle}>Cuentas</Text>
      {(dashboard.accounts ?? []).map((account) => (
        <View key={account.account_id} style={styles.accountRow}>
          <View>
            <Text style={styles.accountName}>{account.name}</Text>
            <Text style={styles.accountType}>{label(account.type)} · {Object.entries(account.balances).map(([currency, amount]) => fmtAccountAmount(amount, currency)).join(" · ")}</Text>
          </View>
          <Text style={styles.accountBalance}>{fmt(account.usd_equivalent)}</Text>
        </View>
      ))}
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
  sectionTitle: { color: c.textSoft, fontSize: 13, fontWeight: "600", marginTop: 16, marginBottom: 12, textTransform: "uppercase", letterSpacing: 0.5 },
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
  rateMuted: { color: c.textDim, fontSize: 12 },
  budgetCard: { backgroundColor: c.bg2, borderRadius: 12, padding: 14, borderWidth: 1, borderColor: c.border, marginBottom: 4 },
  budgetText: { color: c.text, fontSize: 14, fontWeight: "600", marginBottom: 4 },
  errorText,
});
