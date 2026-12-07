import { label as displayLabel } from "@/lib/labels";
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

import { createAccount } from "@/lib/api/client";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";
import type { AccountType, Currency } from "@/lib/api/types";

const ACCOUNT_TYPES: AccountType[] = ["cash", "bank", "wallet"];
const CURRENCIES: Currency[] = ["USD", "USDT", "VES"];

function ChipSelect<T extends string>({
  label,
  options,
  selected,
  multi,
  onToggle,
}: {
  label: string;
  options: T[];
  selected: T[];
  multi: boolean;
  onToggle: (v: T) => void;
}) {
  return (
    <View style={styles.pickerBlock}>
      <Text style={styles.label}>{label}{multi ? " (selecciona las que correspondan)" : ""}</Text>
      <View style={styles.chipRow}>
        {options.map((opt) => {
          const active = selected.includes(opt);
          return (
            <Pressable
              key={opt}
              style={[styles.chip, active && styles.chipActive]}
              onPress={() => onToggle(opt)}
            >
              <Text style={[styles.chipText, active && styles.chipTextActive]}>{displayLabel(opt)}</Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

export default function NewAccountScreen() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [type, setType] = useState<AccountType>("cash");
  const [currency, setCurrency] = useState<Currency>("USD");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function toggleType(t: AccountType) {
    setType(t);
  }

  async function handleCreate() {
    if (!name.trim()) { setError("Escribe el nombre de la cuenta."); return; }
    setLoading(true);
    setError(null);
    try {
      await createAccount({ name: name.trim(), type, supported_currencies: [currency], default_currencies: [currency] });
      router.back();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear la cuenta.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === "ios" ? "padding" : "height"}
    >
      <ScrollView contentContainerStyle={styles.inner} keyboardShouldPersistTaps="handled">
        <Text style={styles.heading}>Nueva cuenta</Text>

        {error ? <Text style={styles.error}>{error}</Text> : null}

        <Text style={styles.label}>Nombre de la cuenta</Text>
        <TextInput
          style={styles.input}
          placeholder="Ej. Efectivo USD, Banesco"
          placeholderTextColor={c.textMuted}
          value={name}
          onChangeText={setName}
        />

        <ChipSelect
          label="Tipo"
          options={ACCOUNT_TYPES}
          selected={[type]}
          multi={false}
          onToggle={toggleType}
        />

        <ChipSelect label="Moneda de la cuenta" options={CURRENCIES}
          selected={[currency]} multi={false} onToggle={setCurrency} />
        <Text style={styles.label}>Esta cuenta registra movimientos en una sola moneda.</Text>

        <Pressable style={[styles.btn, loading && styles.btnDisabled]} onPress={handleCreate} disabled={loading}>
          {loading ? <ActivityIndicator color={c.onPrimary} /> : <Text style={styles.btnText}>Crear cuenta</Text>}
        </Pressable>

        <Pressable style={styles.cancelBtn} onPress={() => router.back()}>
          <Text style={styles.cancelText}>Cancelar</Text>
        </Pressable>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  inner: { padding: 20, paddingBottom: 60 },
  heading: { fontSize: 22, fontWeight: "700", color: c.textWhite, marginBottom: 20 },
  label: { color: c.textMuted, fontSize: 13, marginBottom: 6, marginTop: 4 },
  input: {
    backgroundColor: c.bg2,
    borderRadius: 8,
    padding: 13,
    color: c.text,
    fontSize: 15,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: c.border,
  },
  pickerBlock: { marginBottom: 14 },
  chipRow: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 20,
    backgroundColor: c.bg2,
    borderWidth: 1,
    borderColor: c.border,
  },
  chipActive: { backgroundColor: c.primaryDim, borderColor: c.primaryBorder },
  chipText: { color: c.textMuted, fontSize: 13 },
  chipTextActive: { color: c.primaryLight, fontWeight: "600" },
  btn: {
    backgroundColor: c.primary,
    borderRadius: 8,
    padding: 15,
    alignItems: "center",
    marginTop: 16,
  },
  btnDisabled: { opacity: 0.6 },
  btnText: { color: c.onPrimary, fontWeight: "700", fontSize: 16 },
  cancelBtn: { padding: 15, alignItems: "center", marginTop: 8 },
  cancelText: { color: c.textMuted, fontSize: 15 },
  error: { ...errorText, fontSize: 13, marginBottom: 12, textAlign: "center" },
});
