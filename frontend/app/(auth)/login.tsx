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
        <Text style={styles.subtitle}>Personal finance orchestrator</Text>

        {state.error ? <Text style={styles.error}>{state.error}</Text> : null}

        <TextInput
          style={styles.input}
          placeholder="Email"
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
            placeholder="Password"
            placeholderTextColor={c.textMuted}
            secureTextEntry={!showPassword}
            autoComplete="current-password"
            value={password}
            onChangeText={setPassword}
          />
          <Pressable
            style={styles.eyeButton}
            onPress={() => setShowPassword((v) => !v)}
          >
            <Text style={styles.eyeText}>{showPassword ? "Hide" : "Show"}</Text>
          </Pressable>
        </View>

        <Pressable
          style={[styles.button, state.status === "loading" && styles.buttonDisabled]}
          onPress={handleLogin}
          disabled={state.status === "loading"}
        >
          {state.status === "loading" ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <Text style={styles.buttonText}>Sign in</Text>
          )}
        </Pressable>

        <Pressable style={styles.link} onPress={() => router.push("/(auth)/register")}>
          <Text style={styles.linkText}>New user? Create an account</Text>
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
  eyeButton: {
    paddingHorizontal: 14,
    paddingVertical: 14,
  },
  eyeText: {
    color: c.primaryLight,
    fontSize: 13,
    fontWeight: "500",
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
    color: "#fff",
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
    color: c.expense,
    marginBottom: 12,
    fontSize: 13,
    textAlign: "center",
  },
});
