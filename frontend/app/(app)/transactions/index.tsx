import { ActivityIndicator, FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import { useRouter } from "expo-router";

import { useTransactions } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import type { Transaction } from "@/lib/api/types";

const MONTH_NAMES = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

function fmtDate(iso: string): string {
  const d = new Date(iso);
  return `${MONTH_NAMES[d.getUTCMonth()]} ${d.getUTCDate()}`;
}

function fmtAmount(tx: Transaction): string {
  const prefix = tx.type === "income" ? "+" : tx.type === "expense" ? "−" : "";
  return `${prefix}${Math.abs(tx.amount).toLocaleString("en-US", { minimumFractionDigits: 2 })} ${tx.currency}`;
}

function amountColor(type: Transaction["type"]): string {
  if (type === "income") return c.income;
  if (type === "expense") return c.expense;
  return c.exchange;
}

function TransactionRow({ item }: { item: Transaction }) {
  return (
    <View style={styles.row}>
      <View style={styles.rowLeft}>
        <Text style={styles.desc} numberOfLines={1}>
          {item.description ?? item.category ?? item.type}
        </Text>
        <Text style={styles.date}>{fmtDate(item.date)}</Text>
      </View>
      <Text style={[styles.amount, { color: amountColor(item.type) }]}>
        {fmtAmount(item)}
      </Text>
    </View>
  );
}

export default function TransactionsScreen() {
  const router = useRouter();
  const { transactions, loading, error, refresh } = useTransactions(50);

  return (
    <View style={styles.container}>
      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator color={c.primaryLight} size="large" />
        </View>
      ) : error ? (
        <View style={styles.center}>
          <Text style={styles.errorText}>{error}</Text>
          <Pressable style={styles.retryBtn} onPress={refresh}>
            <Text style={styles.retryText}>Retry</Text>
          </Pressable>
        </View>
      ) : (
        <FlatList
          data={transactions}
          keyExtractor={(t) => t.transaction_id}
          renderItem={({ item }) => <TransactionRow item={item} />}
          contentContainerStyle={styles.list}
          ListHeaderComponent={<Text style={styles.heading}>Transactions</Text>}
          ListEmptyComponent={
            <Text style={styles.emptyText}>No transactions yet.</Text>
          }
          onRefresh={refresh}
          refreshing={loading}
          ItemSeparatorComponent={() => <View style={styles.separator} />}
        />
      )}

      {/* FAB: new transaction */}
      <Pressable
        style={styles.fab}
        onPress={() => router.push("/(app)/transactions/new")}
      >
        <Text style={styles.fabText}>+</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center", gap: 12 },
  list: { padding: 20, paddingBottom: 100 },
  heading: { fontSize: 22, fontWeight: "700", color: c.textWhite, marginBottom: 16 },
  row: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingVertical: 12,
  },
  rowLeft: { flex: 1, marginRight: 12 },
  desc: { color: c.text, fontWeight: "500", fontSize: 15 },
  date: { color: c.textMuted, fontSize: 12, marginTop: 2 },
  amount: { fontWeight: "700", fontSize: 15 },
  separator: { height: 1, backgroundColor: c.border },
  emptyText: { color: c.textMuted, textAlign: "center", marginTop: 40 },
  errorText: { color: c.expense },
  retryBtn: { marginTop: 12, paddingHorizontal: 20, paddingVertical: 8, backgroundColor: c.bg2, borderRadius: 8 },
  retryText: { color: c.text },
  fab: {
    position: "absolute",
    bottom: 28,
    right: 24,
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: c.primary,
    justifyContent: "center",
    alignItems: "center",
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 6,
    elevation: 8,
  },
  fabText: { color: "#fff", fontSize: 28, lineHeight: 32 },
});
