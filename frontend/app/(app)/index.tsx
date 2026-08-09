import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";

import { useDashboard } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";

function fmt(usd: number | undefined | null) {
  return `$${(usd ?? 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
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
  const { dashboard, loading, error } = useDashboard();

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
        <Text style={styles.errorText}>{error ?? "Failed to load dashboard"}</Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.heading}>Dashboard</Text>

      {/* Net worth */}
      <View style={styles.netWorthCard}>
        <Text style={styles.netWorthLabel}>Net Worth</Text>
        <Text style={styles.netWorthValue}>{fmt(dashboard.total_balance_usd)}</Text>
      </View>

      {/* Monthly stats */}
      <View style={styles.statsRow}>
        <StatCard label="Income" value={fmt(dashboard.income_this_month_usd)} accent={c.income} />
        <StatCard label="Expenses" value={fmt(dashboard.expenses_this_month_usd)} accent={c.expense} />
      </View>
      <View style={styles.statsRow}>
        <StatCard label="Savings" value={fmt(dashboard.savings_this_month_usd)} accent={c.savings} />
        <StatCard label="Accounts" value={String(dashboard.accounts?.length ?? 0)} />
      </View>

      {/* Account list */}
      <Text style={styles.sectionTitle}>Accounts</Text>
      {(dashboard.accounts ?? []).map((acc) => (
        <View key={acc.account_id} style={styles.accountRow}>
          <View>
            <Text style={styles.accountName}>{acc.name}</Text>
            <Text style={styles.accountType}>{acc.account_type}</Text>
          </View>
          <Text style={styles.accountBalance}>
            {(acc.balance ?? 0).toLocaleString("en-US", { minimumFractionDigits: 2 })} {acc.currency}
          </Text>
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
  errorText: { color: c.expense },
});
