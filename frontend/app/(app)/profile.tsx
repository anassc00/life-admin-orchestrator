import { Pressable, StyleSheet, Text, View } from "react-native";

import { useAuth } from "@/features/auth/authStore";

export default function ProfileScreen() {
  const { state, signOut } = useAuth();
  const user = state.user;

  return (
    <View style={styles.container}>
      <Text style={styles.heading}>Profile</Text>

      {user && (
        <View style={styles.card}>
          <Text style={styles.name}>{user.full_name}</Text>
          <Text style={styles.email}>{user.email}</Text>
          {user.is_admin && <Text style={styles.badge}>Admin</Text>}
        </View>
      )}

      <Pressable style={styles.logoutButton} onPress={signOut}>
        <Text style={styles.logoutText}>Sign out</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#1e1040", padding: 24 },
  heading: { fontSize: 24, fontWeight: "700", color: "#fff", marginBottom: 20 },
  card: {
    backgroundColor: "#2d1f6e",
    borderRadius: 12,
    padding: 20,
    marginBottom: 24,
  },
  name: { color: "#fff", fontSize: 18, fontWeight: "700" },
  email: { color: "#9ca3af", marginTop: 4 },
  badge: {
    marginTop: 8,
    color: "#a78bfa",
    fontWeight: "600",
    fontSize: 12,
    textTransform: "uppercase",
  },
  logoutButton: {
    backgroundColor: "#7f1d1d",
    borderRadius: 8,
    padding: 15,
    alignItems: "center",
  },
  logoutText: { color: "#fff", fontWeight: "600" },
});
