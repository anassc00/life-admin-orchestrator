import { label } from "@/lib/labels";
import { ActivityIndicator, FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import { useRouter } from "expo-router";

import { useAccounts } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";
import type { AccountSummary } from "@/lib/api/types";

function AccountCard({ item }: { item: AccountSummary }) {
  return (
    <View style={styles.card}>
      <View style={styles.cardLeft}>
        <Text style={styles.name}>{item.name}</Text>
        <Text style={styles.type}>{label(item.type)}</Text>
      </View>
      <Text style={styles.balance}>
        {Number(item.current_balance?.[item.supported_currencies[0]] ?? 0).toLocaleString("es-VE", { minimumFractionDigits: 2 })} {item.supported_currencies[0]}
      </Text>
    </View>
  );
}

export default function AccountsScreen() {
  const router = useRouter();
  const { accounts, loading, error, refresh } = useAccounts();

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
          data={accounts}
          keyExtractor={(a) => a.account_id}
          renderItem={({ item }) => <AccountCard item={item} />}
          contentContainerStyle={styles.list}
          ListHeaderComponent={<Text style={styles.heading}>Cuentas</Text>}
          ListEmptyComponent={
            <Text style={styles.emptyText}>Todavía no tienes cuentas. Pulsa + para crear una.</Text>
          }
          onRefresh={refresh}
          refreshing={loading}
        />
      )}

      {/* FAB: new account */}
      <Pressable
        style={styles.fab}
        onPress={() => router.push("/(app)/finance/new-account")}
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
  card: {
    backgroundColor: c.bg2,
    borderRadius: 12,
    padding: 16,
    marginBottom: 10,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    borderWidth: 1,
    borderColor: c.border,
  },
  cardLeft: { flex: 1 },
  name: { color: c.text, fontWeight: "600", fontSize: 15 },
  type: { color: c.textMuted, fontSize: 12, marginTop: 2 },
  balance: { color: c.primaryLight, fontWeight: "700", fontSize: 16 },
  emptyText: { color: c.textMuted, textAlign: "center", marginTop: 40 },
  errorText,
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
    elevation: 8,
  },
  fabText: { color: c.onPrimary, fontSize: 28, lineHeight: 32 },
});
