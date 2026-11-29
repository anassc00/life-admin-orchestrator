import { label } from "@/lib/labels";
import { ActivityIndicator, FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import { useRouter } from "expo-router";

import { useTransactions } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import type { Transaction } from "@/lib/api/types";

const MONTH_NAMES = [
  "Ene", "Feb", "Mar", "Abr", "May", "Jun",
  "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
];

function fmtDate(iso: string): string {
  const d = new Date(iso);
  return `${MONTH_NAMES[d.getUTCMonth()]} ${d.getUTCDate()}`;
}

function fmtAmount(tx: Transaction): string {
  const prefix = tx.type === "income" || tx.type === "savings" ? "+" : tx.type === "expense" || tx.type === "savings_withdrawal" ? "−" : "";
  return `${prefix}${Math.abs(tx.amount).toLocaleString("es-VE", { minimumFractionDigits: 2 })} ${tx.currency}`;
}

function usdEquivalent(tx: Transaction): number | null {
  if (typeof tx.amount_usd === "number" && Number.isFinite(tx.amount_usd)) {
    return Math.abs(tx.amount_usd);
  }

  // Compatibility fallback for older income/expense rows created before the
  // immutable USD snapshot was added to the transaction response.
  if (tx.type === "exchange_in" || tx.type === "exchange_out" || tx.type === "exchange") {
    return null;
  }
  if (tx.currency === "USD" || tx.currency === "USDT") return Math.abs(tx.amount);
  if (tx.currency === "VES" && tx.exchange_rate && tx.exchange_rate > 0) {
    return Math.abs(tx.amount) / tx.exchange_rate;
  }
  return null;
}

function fmtUsdEquivalent(tx: Transaction): string | null {
  const equivalent = usdEquivalent(tx);
  return equivalent === null
    ? null
    : `≈ ${equivalent.toLocaleString("es-VE", { minimumFractionDigits: 2, maximumFractionDigits: 4 })} USD`;
}

function amountColor(type: Transaction["type"]): string {
  if (type === "income") return c.income;
  if (type === "expense" || type === "savings_withdrawal") return c.expense;
  if (type === "savings") return c.savings;
  return c.exchange;
}

function TransactionRow({ item }: { item: Transaction }) {
  const usd = fmtUsdEquivalent(item);
  const title = item.description
    || (item.category === "other_payments" && item.notes ? item.notes : null)
    || (item.category ? label(item.category) : label(item.type));
  return (
    <View style={styles.row}>
      <View style={styles.rowLeft}>
        <Text style={styles.desc} numberOfLines={1}>
          {title}
        </Text>
        <Text style={styles.date}>{fmtDate(item.date)}</Text>
      </View>
      <View style={styles.amountBlock}>
        <Text style={[styles.amount, { color: amountColor(item.type) }]}>{fmtAmount(item)}</Text>
        {usd ? <Text style={styles.usdAmount}>{usd}</Text> : null}
      </View>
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
            <Text style={styles.retryText}>Reintentar</Text>
          </Pressable>
        </View>
      ) : (
        <FlatList
          data={transactions}
          keyExtractor={(t) => t.transaction_id}
          renderItem={({ item }) => <TransactionRow item={item} />}
          contentContainerStyle={styles.list}
          ListHeaderComponent={<Text style={styles.heading}>Movimientos</Text>}
          ListEmptyComponent={
            <Text style={styles.emptyText}>Todavía no hay movimientos.</Text>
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
  amountBlock: { alignItems: "flex-end" },
  amount: { fontWeight: "700", fontSize: 15 },
  usdAmount: { color: c.textMuted, fontSize: 12, marginTop: 3 },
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
  fabText: { color: c.onPrimary, fontSize: 28, lineHeight: 32 },
});
