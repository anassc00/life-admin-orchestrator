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

import { useAuth } from "@/features/auth/authStore";

export default function LoginScreen() {
  const { state, signIn } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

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
          placeholderTextColor="#9ca3af"
          keyboardType="email-address"
          autoCapitalize="none"
          autoComplete="email"
          value={email}
          onChangeText={setEmail}
        />
        <TextInput
          style={styles.input}
          placeholder="Password"
          placeholderTextColor="#9ca3af"
          secureTextEntry
          autoComplete="current-password"
          value={password}
          onChangeText={setPassword}
        />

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
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#1e1040",
    justifyContent: "center",
    padding: 24,
  },
  card: {
    backgroundColor: "#2d1f6e",
    borderRadius: 16,
    padding: 28,
  },
  title: {
    fontSize: 28,
    fontWeight: "700",
    color: "#fff",
    textAlign: "center",
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: "#a78bfa",
    textAlign: "center",
    marginBottom: 28,
  },
  input: {
    backgroundColor: "#1e1040",
    borderRadius: 8,
    padding: 14,
    color: "#fff",
    marginBottom: 12,
    fontSize: 15,
  },
  button: {
    backgroundColor: "#7c3aed",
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
  error: {
    color: "#f87171",
    marginBottom: 12,
    fontSize: 13,
    textAlign: "center",
  },
});
