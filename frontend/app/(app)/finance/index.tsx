import { ActivityIndicator, FlatList, StyleSheet, Text, View } from "react-native";

import { useAccounts } from "@/features/finance/useFinance";
import type { AccountSummary } from "@/lib/api/types";

function AccountCard({ item }: { item: AccountSummary }) {
  return (
    <View style={styles.card}>
      <Text style={styles.name}>{item.name}</Text>
      <Text style={styles.type}>{item.account_type}</Text>
      <Text style={styles.balance}>
        {item.balance.toLocaleString("en-US", { minimumFractionDigits: 2 })} {item.currency}
      </Text>
    </View>
  );
}

export default function FinanceScreen() {
  const { accounts, loading, error } = useAccounts();

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color="#a78bfa" size="large" />
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.center}>
        <Text style={styles.errorText}>{error}</Text>
      </View>
    );
  }

  return (
    <FlatList
      data={accounts}
      keyExtractor={(a) => a.account_id}
      renderItem={({ item }) => <AccountCard item={item} />}
      contentContainerStyle={styles.list}
      ListHeaderComponent={<Text style={styles.heading}>Accounts</Text>}
    />
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, justifyContent: "center", alignItems: "center" },
  list: { padding: 20 },
  heading: { fontSize: 22, fontWeight: "700", color: "#fff", marginBottom: 16 },
  card: {
    backgroundColor: "#2d1f6e",
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
  },
  name: { color: "#fff", fontWeight: "600", fontSize: 16 },
  type: { color: "#9ca3af", fontSize: 12, marginTop: 2 },
  balance: { color: "#a78bfa", fontWeight: "700", fontSize: 18, marginTop: 8 },
  errorText: { color: "#f87171" },
});
