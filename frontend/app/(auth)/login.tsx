import { PasswordToggle } from "@/components/PasswordToggle";
import { useState } from "react";
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { useRouter } from "expo-router";

import { useAuth } from "@/features/auth/authStore";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";

export default function LoginScreen() {
  const { state, signIn } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  async function handleLogin() {
    if (!email || !password) return;
    await signIn(email, password);
  }

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === "ios" ? "padding" : "height"}
    >
      <View style={styles.card}>
        <Text style={styles.title}>Life Admin</Text>
        <Text style={styles.subtitle}>Organiza tus finanzas personales</Text>

        {state.error ? <Text style={styles.error}>{state.error}</Text> : null}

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
            autoComplete="current-password"
            value={password}
            onChangeText={setPassword}
          />
          <PasswordToggle visible={showPassword} onPress={() => setShowPassword((v) => !v)} />
        </View>

        <Pressable
          style={[styles.button, state.status === "loading" && styles.buttonDisabled]}
          onPress={handleLogin}
          disabled={state.status === "loading"}
        >
          {state.status === "loading" ? (
            <ActivityIndicator color={c.onPrimary} />
          ) : (
            <Text style={styles.buttonText}>Iniciar sesión</Text>
          )}
        </Pressable>

        <Pressable style={styles.link} onPress={() => router.push("/(auth)/register")}>
          <Text style={styles.linkText}>¿Eres nuevo? Crea una cuenta</Text>
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: c.bg1,
    justifyContent: "center",
    padding: 24,
  },
  card: {
    backgroundColor: c.bg2,
    borderRadius: 16,
    padding: 28,
  },
  title: {
    fontSize: 28,
    fontWeight: "700",
    color: c.textWhite,
    textAlign: "center",
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: c.primaryLight,
    textAlign: "center",
    marginBottom: 28,
  },
  input: {
    backgroundColor: c.bg1,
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
    backgroundColor: c.bg1,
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
  buttonDisabled: {
    opacity: 0.6,
  },
  buttonText: {
    color: c.onPrimary,
    fontWeight: "600",
    fontSize: 16,
  },
  link: {
    marginTop: 16,
    alignItems: "center",
  },
  linkText: {
    color: c.primaryLight,
    fontSize: 13,
  },
  error: {
    ...errorText,
    marginBottom: 12,
    fontSize: 13,
    textAlign: "center",
  },
});
