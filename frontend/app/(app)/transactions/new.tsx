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

import { registerIncome, registerExpense, registerExchange } from "@/lib/api/client";
import { useAccounts } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import type { Currency, IncomeCategory } from "@/lib/api/types";

type TxType = "income" | "expense" | "exchange";

const CURRENCIES: Currency[] = ["USD", "USDT", "VES", "MXN"];
const INCOME_CATEGORIES: IncomeCategory[] = ["salary", "professional_fees", "other_payments"];
const INCOME_CATEGORY_LABELS: Record<IncomeCategory, string> = {
  salary: "Salary",
  professional_fees: "Professional fees",
  other_payments: "Other payments",
};

function today(): string {
  return new Date().toISOString().split("T")[0];
}

function Picker<T extends string>({
  label,
  options,
  value,
  labelFor,
  onSelect,
}: {
  label: string;
  options: T[];
  value: T;
  labelFor?: (v: T) => string;
  onSelect: (v: T) => void;
}) {
  return (
    <View style={styles.pickerBlock}>
      <Text style={styles.label}>{label}</Text>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.chipRow}>
        {options.map((opt) => (
          <Pressable
            key={opt}
            style={[styles.chip, value === opt && styles.chipActive]}
            onPress={() => onSelect(opt)}
          >
            <Text style={[styles.chipText, value === opt && styles.chipTextActive]}>
              {labelFor ? labelFor(opt) : opt}
            </Text>
          </Pressable>
        ))}
      </ScrollView>
    </View>
  );
}

export default function NewTransactionScreen() {
  const router = useRouter();
  const { accounts } = useAccounts();

  const [txType, setTxType] = useState<TxType>("income");
  const [accountId, setAccountId] = useState<string>("");
  const [srcAccountId, setSrcAccountId] = useState<string>("");
  const [dstAccountId, setDstAccountId] = useState<string>("");
  const [amount, setAmount] = useState("");
  const [amountIn, setAmountIn] = useState("");
  const [currency, setCurrency] = useState<Currency>("USD");
  const [currencyIn, setCurrencyIn] = useState<Currency>("VES");
  const [rate, setRate] = useState("1");
  const [category, setCategory] = useState<IncomeCategory>("salary");
  const [categoryName, setCategoryName] = useState("");
  const [description, setDescription] = useState("");
  const [date, setDate] = useState(today());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const accountOptions = accounts.map((a) => ({ id: a.account_id, label: `${a.name} (${a.currency})` }));

  async function handleSubmit() {
    setError(null);
    setLoading(true);
    try {
      if (txType === "income") {
        if (!accountId || !amount) { setError("Account and amount are required."); return; }
        await registerIncome({
          account_id: accountId,
          amount: parseFloat(amount),
          currency,
          exchange_rate: parseFloat(rate) || 1,
          category,
          is_base_salary: category === "salary",
          date,
        });
      } else if (txType === "expense") {
        if (!accountId || !amount || !categoryName) { setError("Account, amount, and category are required."); return; }
        await registerExpense({
          account_id: accountId,
          category_name: categoryName,
          amount: parseFloat(amount),
          currency,
          exchange_rate: parseFloat(rate) || 1,
          date,
          description: description || undefined,
        });
      } else {
        if (!srcAccountId || !dstAccountId || !amount || !amountIn) {
          setError("Both accounts and both amounts are required.");
          return;
        }
        await registerExchange({
          source_account_id: srcAccountId,
          dest_account_id: dstAccountId,
          amount_out: parseFloat(amount),
          currency_out: currency,
          amount_in: parseFloat(amountIn),
          currency_in: currencyIn,
          exchange_rate: parseFloat(rate) || 1,
          date,
        });
      }
      router.back();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save transaction.");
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
        <Text style={styles.heading}>New Transaction</Text>

        {/* Type selector */}
        <Picker
          label="Type"
          options={["income", "expense", "exchange"] as TxType[]}
          value={txType}
          onSelect={(v) => { setTxType(v); setError(null); }}
        />

        {error ? <Text style={styles.error}>{error}</Text> : null}

        {/* ---------- INCOME ---------- */}
        {txType === "income" && (
          <>
            <Picker label="Account" options={accountOptions.map((a) => a.id)} value={accountId}
              labelFor={(id) => accountOptions.find((a) => a.id === id)?.label ?? id}
              onSelect={setAccountId} />
            <Picker label="Category" options={INCOME_CATEGORIES} value={category}
              labelFor={(v) => INCOME_CATEGORY_LABELS[v]} onSelect={setCategory} />
            <Picker label="Currency" options={CURRENCIES} value={currency} onSelect={setCurrency} />
            <Text style={styles.label}>Amount</Text>
            <TextInput style={styles.input} placeholder="0.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={amount} onChangeText={setAmount} />
            {currency !== "USD" && (
              <>
                <Text style={styles.label}>Exchange rate (to USD)</Text>
                <TextInput style={styles.input} placeholder="1.00" placeholderTextColor={c.textMuted}
                  keyboardType="decimal-pad" value={rate} onChangeText={setRate} />
              </>
            )}
            <Text style={styles.label}>Date (YYYY-MM-DD)</Text>
            <TextInput style={styles.input} value={date} onChangeText={setDate} placeholderTextColor={c.textMuted} />
          </>
        )}

        {/* ---------- EXPENSE ---------- */}
        {txType === "expense" && (
          <>
            <Picker label="Account" options={accountOptions.map((a) => a.id)} value={accountId}
              labelFor={(id) => accountOptions.find((a) => a.id === id)?.label ?? id}
              onSelect={setAccountId} />
            <Text style={styles.label}>Category name</Text>
            <TextInput style={styles.input} placeholder="e.g. food, rent" placeholderTextColor={c.textMuted}
              value={categoryName} onChangeText={setCategoryName} />
            <Picker label="Currency" options={CURRENCIES} value={currency} onSelect={setCurrency} />
            <Text style={styles.label}>Amount</Text>
            <TextInput style={styles.input} placeholder="0.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={amount} onChangeText={setAmount} />
            {currency !== "USD" && (
              <>
                <Text style={styles.label}>Exchange rate (to USD)</Text>
                <TextInput style={styles.input} placeholder="1.00" placeholderTextColor={c.textMuted}
                  keyboardType="decimal-pad" value={rate} onChangeText={setRate} />
              </>
            )}
            <Text style={styles.label}>Description (optional)</Text>
            <TextInput style={styles.input} placeholder="Notes…" placeholderTextColor={c.textMuted}
              value={description} onChangeText={setDescription} />
            <Text style={styles.label}>Date (YYYY-MM-DD)</Text>
            <TextInput style={styles.input} value={date} onChangeText={setDate} placeholderTextColor={c.textMuted} />
          </>
        )}

        {/* ---------- EXCHANGE ---------- */}
        {txType === "exchange" && (
          <>
            <Picker label="From account" options={accountOptions.map((a) => a.id)} value={srcAccountId}
              labelFor={(id) => accountOptions.find((a) => a.id === id)?.label ?? id}
              onSelect={setSrcAccountId} />
            <Picker label="From currency" options={CURRENCIES} value={currency} onSelect={setCurrency} />
            <Text style={styles.label}>Amount out</Text>
            <TextInput style={styles.input} placeholder="0.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={amount} onChangeText={setAmount} />
            <Picker label="To account" options={accountOptions.map((a) => a.id)} value={dstAccountId}
              labelFor={(id) => accountOptions.find((a) => a.id === id)?.label ?? id}
              onSelect={setDstAccountId} />
            <Picker label="To currency" options={CURRENCIES} value={currencyIn} onSelect={setCurrencyIn} />
            <Text style={styles.label}>Amount in</Text>
            <TextInput style={styles.input} placeholder="0.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={amountIn} onChangeText={setAmountIn} />
            <Text style={styles.label}>Exchange rate</Text>
            <TextInput style={styles.input} placeholder="1.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={rate} onChangeText={setRate} />
            <Text style={styles.label}>Date (YYYY-MM-DD)</Text>
            <TextInput style={styles.input} value={date} onChangeText={setDate} placeholderTextColor={c.textMuted} />
          </>
        )}

        <Pressable style={[styles.submitBtn, loading && styles.btnDisabled]} onPress={handleSubmit} disabled={loading}>
          {loading ? <ActivityIndicator color="#fff" /> : <Text style={styles.submitText}>Save</Text>}
        </Pressable>

        <Pressable style={styles.cancelBtn} onPress={() => router.back()}>
          <Text style={styles.cancelText}>Cancel</Text>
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
  pickerBlock: { marginBottom: 12 },
  chipRow: { flexDirection: "row" },
  chip: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 20,
    backgroundColor: c.bg2,
    marginRight: 8,
    borderWidth: 1,
    borderColor: c.border,
  },
  chipActive: { backgroundColor: c.primaryDim, borderColor: c.primaryBorder },
  chipText: { color: c.textMuted, fontSize: 13 },
  chipTextActive: { color: c.primaryLight, fontWeight: "600" },
  submitBtn: {
    backgroundColor: c.primary,
    borderRadius: 8,
    padding: 15,
    alignItems: "center",
    marginTop: 16,
  },
  btnDisabled: { opacity: 0.6 },
  submitText: { color: "#fff", fontWeight: "700", fontSize: 16 },
  cancelBtn: { padding: 15, alignItems: "center", marginTop: 8 },
  cancelText: { color: c.textMuted, fontSize: 15 },
  error: { color: c.expense, fontSize: 13, marginBottom: 12, textAlign: "center" },
});
