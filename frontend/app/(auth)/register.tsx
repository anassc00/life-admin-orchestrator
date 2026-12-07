import { PasswordToggle } from "@/components/PasswordToggle";
import { useState } from "react";
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { useRouter } from "expo-router";

import { useAuth } from "@/features/auth/authStore";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";

export default function RegisterScreen() {
  const router = useRouter();
  const { state, signUp } = useAuth();
  const [alias, setAlias] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const loading = state.status === "loading";
  const [error, setError] = useState<string | null>(null);

  async function handleRegister() {
    if (loading) return;
    if (!alias.trim() || !email.trim() || !password) {
      setError("Completa el alias, el correo y la contraseña.");
      return;
    }
    setError(null);
    await signUp(alias.trim(), email.trim(), password);
  }

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === "ios" ? "padding" : "height"}
    >
      <ScrollView contentContainerStyle={styles.inner} keyboardShouldPersistTaps="handled">
        <Text style={styles.title}>Crear cuenta</Text>
        <Text style={styles.subtitle}>Life Admin</Text>

        {error || state.error ? <Text style={styles.error}>{error || state.error}</Text> : null}

        <TextInput
          style={styles.input}
          placeholder="Alias de usuario"
          accessibilityLabel="Alias de usuario"
          placeholderTextColor={c.textMuted}
          autoCapitalize="none"
          autoCorrect={false}
          autoComplete="username"
          maxLength={150}
          value={alias}
          onChangeText={setAlias}
        />
        <TextInput
          style={styles.input}
          placeholder="Correo electrónico"
          placeholderTextColor={c.textMuted}
          keyboardType="email-address"
          autoCapitalize="none"
          autoComplete="email"
          value={email}
          onChangeText={setEmail}
        />
        <View style={styles.passwordRow}>
          <TextInput
            style={styles.passwordInput}
            placeholder="Contraseña"
            placeholderTextColor={c.textMuted}
            secureTextEntry={!showPassword}
            autoCapitalize="none"
            autoCorrect={false}
            accessibilityLabel="Contraseña"
            autoComplete="new-password"
            value={password}
            onChangeText={setPassword}
          />
          <PasswordToggle visible={showPassword} onPress={() => setShowPassword((v) => !v)} />
        </View>

        <Pressable
          style={[styles.button, loading && styles.buttonDisabled]}
          onPress={handleRegister}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color={c.onPrimary} />
          ) : (
            <Text style={styles.buttonText}>Crear cuenta y entrar</Text>
          )}
        </Pressable>

        <Pressable style={styles.link} onPress={() => router.replace("/(auth)/login")}>
          <Text style={styles.linkText}>¿Ya tienes una cuenta? Inicia sesión</Text>
        </Pressable>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  inner: { padding: 24, paddingTop: 60 },
  title: { fontSize: 28, fontWeight: "700", color: c.textWhite, textAlign: "center", marginBottom: 4 },
  subtitle: { fontSize: 14, color: c.primaryLight, textAlign: "center", marginBottom: 28 },
  input: {
    backgroundColor: c.bg2,
    borderRadius: 8,
    padding: 14,
    color: c.text,
    marginBottom: 12,
    fontSize: 15,
    borderWidth: 1,
    borderColor: c.border,
  },
  passwordRow: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: c.bg2,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: c.border,
    marginBottom: 12,
  },
  passwordInput: {
    flex: 1,
    padding: 14,
    color: c.text,
    fontSize: 15,
  },
  button: {
    backgroundColor: c.primary,
    borderRadius: 8,
    padding: 15,
    alignItems: "center",
    marginTop: 8,
  },
  buttonDisabled: { opacity: 0.6 },
  buttonText: { color: c.onPrimary, fontWeight: "600", fontSize: 16 },
  link: { marginTop: 20, alignItems: "center" },
  linkText: { color: c.primaryLight, fontSize: 14 },
  error: { ...errorText, marginBottom: 12, fontSize: 13, textAlign: "center" },
});
