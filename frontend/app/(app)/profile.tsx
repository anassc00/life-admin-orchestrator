import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { useRouter } from "expo-router";
import Constants from "expo-constants";

import { useAuth } from "@/features/auth/authStore";
import { colors as c } from "@/lib/theme/tokens";

export default function ProfileScreen() {
  const { state, signOut } = useAuth();
  const router = useRouter();
  const user = state.user;
  const appVersion = Constants.expoConfig?.version ?? "—";

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.heading}>Perfil</Text>

      {user && (
        <View style={styles.card}>
          <Text style={styles.name}>{user.full_name}</Text>
          <Text style={styles.email}>{user.email}</Text>
          {user.is_admin && <Text style={styles.badge}>Administrador</Text>}
        </View>
      )}

      <Pressable accessibilityRole="button" style={styles.menuItem} onPress={() => router.push("/(app)/finance/")}>
        <Text style={styles.menuLabel}>Cuentas</Text>
        <Text style={styles.menuArrow}>›</Text>
      </Pressable>

      <Pressable style={styles.menuItem} onPress={() => router.push("/(app)/categories")}>
        <Text style={styles.menuLabel}>Categorías</Text>
        <Text style={styles.menuArrow}>›</Text>
      </Pressable>

      <Pressable style={styles.menuItem} onPress={() => router.push("/(app)/reports/")}>
        <Text style={styles.menuLabel}>Informe</Text>
        <Text style={styles.menuArrow}>›</Text>
      </Pressable>

      <View style={styles.divider} />

      <Pressable style={styles.logoutButton} onPress={signOut}>
        <Text style={styles.logoutText}>Cerrar sesión</Text>
      </Pressable>

      <Text style={styles.version}>Versión {appVersion}</Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  content: { padding: 24, paddingBottom: 60 },
  heading: { fontSize: 24, fontWeight: "700", color: c.textWhite, marginBottom: 20 },
  card: {
    backgroundColor: c.bg2,
    borderRadius: 12,
    padding: 20,
    marginBottom: 24,
    borderWidth: 1,
    borderColor: c.border,
  },
  name: { color: c.text, fontSize: 18, fontWeight: "700" },
  email: { color: c.textMuted, marginTop: 4 },
  badge: {
    marginTop: 8,
    color: c.primaryLight,
    fontWeight: "600",
    fontSize: 12,
    textTransform: "uppercase",
  },
  menuItem: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingVertical: 16,
    borderBottomWidth: 1,
    borderColor: c.border,
  },
  menuLabel: { color: c.text, fontSize: 15 },
  menuArrow: { color: c.textMuted, fontSize: 18 },
  divider: { height: 24 },
  logoutButton: {
    backgroundColor: "rgba(239, 68, 68, 0.12)",
    borderRadius: 8,
    padding: 15,
    alignItems: "center",
    borderWidth: 1,
    borderColor: c.danger,
  },
  logoutText: { color: c.danger, fontWeight: "600" },
  version: { color: c.textMuted, fontSize: 12, textAlign: "center", marginTop: 28 },
});
