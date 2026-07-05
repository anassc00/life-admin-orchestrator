import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";

import { useDashboard } from "@/features/finance/useFinance";

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.statCard}>
      <Text style={styles.statLabel}>{label}</Text>
      <Text style={styles.statValue}>{value}</Text>
    </View>
  );
}

function fmt(usd: number) {
  return `$${usd.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export default function DashboardScreen() {
  const { dashboard, loading, error } = useDashboard();

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color="#a78bfa" size="large" />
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

      <View style={styles.statsRow}>
        <StatCard label="Net Worth" value={fmt(dashboard.total_balance_usd)} />
        <StatCard label="Income" value={fmt(dashboard.income_this_month_usd)} />
      </View>
      <View style={styles.statsRow}>
        <StatCard label="Expenses" value={fmt(dashboard.expenses_this_month_usd)} />
        <StatCard label="Savings" value={fmt(dashboard.savings_this_month_usd)} />
      </View>

      <Text style={styles.sectionTitle}>Accounts</Text>
      {dashboard.accounts.map((acc) => (
        <View key={acc.account_id} style={styles.accountRow}>
          <View>
            <Text style={styles.accountName}>{acc.name}</Text>
            <Text style={styles.accountType}>{acc.account_type}</Text>
          </View>
          <Text style={styles.accountBalance}>
            {acc.balance.toLocaleString("en-US", { minimumFractionDigits: 2 })} {acc.currency}
          </Text>
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#1e1040" },
  content: { padding: 20 },
  center: { flex: 1, justifyContent: "center", alignItems: "center", backgroundColor: "#1e1040" },
  heading: { fontSize: 24, fontWeight: "700", color: "#fff", marginBottom: 20 },
  statsRow: { flexDirection: "row", gap: 12, marginBottom: 12 },
  statCard: {
    flex: 1,
    backgroundColor: "#2d1f6e",
    borderRadius: 12,
    padding: 16,
  },
  statLabel: { color: "#a78bfa", fontSize: 12, marginBottom: 4 },
  statValue: { color: "#fff", fontSize: 18, fontWeight: "700" },
  sectionTitle: { color: "#fff", fontSize: 16, fontWeight: "600", marginTop: 16, marginBottom: 12 },
  accountRow: {
    backgroundColor: "#2d1f6e",
    borderRadius: 10,
    padding: 14,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
  },
  accountName: { color: "#fff", fontWeight: "600" },
  accountType: { color: "#9ca3af", fontSize: 12, marginTop: 2 },
  accountBalance: { color: "#a78bfa", fontWeight: "700" },
  errorText: { color: "#f87171" },
});
