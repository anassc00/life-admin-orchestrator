import { label } from "@/lib/labels";
import { useEffect, useState } from "react";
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
import { Ionicons } from "@expo/vector-icons";

import { getBudgetPlans, registerIncome, registerExpense, registerExchange } from "@/lib/api/client";
import { useAccounts, useCategories } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";
import { caracasDate } from "@/lib/date";
import type { BudgetPlanSummary, Currency, IncomeCategory } from "@/lib/api/types";

type TxType = "income" | "expense" | "exchange";

const INCOME_CATEGORIES: IncomeCategory[] = ["salary", "professional_fees", "other_payments"];
const INCOME_CATEGORY_LABELS: Record<IncomeCategory, string> = {
  salary: "Sueldo",
  professional_fees: "Honorarios profesionales",
  other_payments: "Otros",
};

function today(): string {
  return caracasDate();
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
  const { categories } = useCategories();


  const [txType, setTxType] = useState<TxType>("income");
  const [accountId, setAccountId] = useState<string>("");
  const [srcAccountId, setSrcAccountId] = useState<string>("");
  const [dstAccountId, setDstAccountId] = useState<string>("");
  const [amount, setAmount] = useState("");
  const [amountIn, setAmountIn] = useState("");
  const [category, setCategory] = useState<IncomeCategory>("salary");
  const [categoryName, setCategoryName] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [parentCategoryId, setParentCategoryId] = useState("");
  const [description, setDescription] = useState("");
  const [incomeNotes, setIncomeNotes] = useState("");
  const [date, setDate] = useState(today());
  const [budgetOptions, setBudgetOptions] = useState<BudgetPlanSummary[]>([]);
  const [budgetPlanId, setBudgetPlanId] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const accountCurrency = (id: string): Currency | undefined =>
    accounts.find((account) => account.account_id === id)?.supported_currencies?.[0];
  const currency = accountCurrency(txType === "exchange" ? srcAccountId : accountId);
  const currencyIn = accountCurrency(dstAccountId);
  const accountOptions = accounts
    .filter((account) => txType !== "expense" || Number(account.current_balance?.[account.supported_currencies[0]] ?? 0) > 0)
    .map((account) => ({ id: account.account_id, label: `${account.name} (${account.supported_currencies[0]})` }));
  const sourceAccountOptions = accounts
    .filter((account) => Number(account.current_balance?.[account.supported_currencies[0]] ?? 0) > 0)
    .map((account) => ({ id: account.account_id, label: `${account.name} (${account.supported_currencies[0]})` }));
  const destinationAccountOptions = accounts
    .filter((account) => account.account_id !== srcAccountId && (!currency || account.supported_currencies[0] !== currency))
    .map((account) => ({ id: account.account_id, label: `${account.name} (${account.supported_currencies[0]})` }));
  const parentCategories = categories.filter((item) => !item.parent_category_id);
  const subcategories = categories.filter((item) => item.parent_category_id === parentCategoryId);

  function openCategoryCreator(parentId?: string) {
    router.push({ pathname: "/(app)/new-category", params: parentId ? { parentId } : {} });
  }

  useEffect(() => {
    if (txType !== "income" && txType !== "expense") return;
    let cancelled = false;
    getBudgetPlans().then((plans) => {
      if (cancelled) return;
      setBudgetOptions(plans);
      setBudgetPlanId((current) => current && plans.some((p) => p.plan_id === current) ? current : "");
    }).catch(() => {
      if (!cancelled) setBudgetOptions([]);
    });
    return () => { cancelled = true; };
  }, [txType]);

  useEffect(() => {
    const valid = txType === "exchange"
      ? sourceAccountOptions.some((account) => account.id === srcAccountId)
      : accountOptions.some((account) => account.id === accountId);
    if (txType === "exchange") {
      if (!valid) setSrcAccountId("");
      if (!destinationAccountOptions.some((account) => account.id === dstAccountId)) setDstAccountId("");
    } else if (!valid) {
      setAccountId("");
    }
  }, [txType, currency, currencyIn, accounts, accountId, srcAccountId, dstAccountId]);

  async function handleSubmit() {
    setError(null);
    setLoading(true);
    try {
      if (txType === "income") {
        if (!accountId || !currency || !amount) { setError("Selecciona una cuenta e introduce el monto."); return; }
        await registerIncome({
          account_id: accountId,
          amount: parseFloat(amount.replace(",", ".")),
          currency,
          category,
          is_base_salary: category === "salary",
          notes: category === "other_payments" ? incomeNotes.trim() || undefined : undefined,
          date,
          budget_plan_id: budgetPlanId || undefined,
        });
      } else if (txType === "expense") {
        if (!accountId || !currency || !amount || !categoryName) { setError("Selecciona la cuenta, el monto y la categoría."); return; }
        await registerExpense({
          account_id: accountId,
          category_name: categories.find((item) => item.category_id === categoryId)?.name ?? categoryName,
          category_id: categoryId || undefined,
          amount: parseFloat(amount.replace(",", ".")),
          currency,
          date,
          description: description || undefined,
          budget_plan_id: budgetPlanId || undefined,
        });
      } else {
        if (!srcAccountId || !dstAccountId || !currency || !currencyIn || !amount || !amountIn) {
          setError("Selecciona ambas cuentas e introduce ambos montos.");
          return;
        }
        await registerExchange({
          source_account_id: srcAccountId,
          dest_account_id: dstAccountId,
          amount_out: parseFloat(amount.replace(",", ".")),
          currency_out: currency,
          amount_in: parseFloat(amountIn.replace(",", ".")),
          currency_in: currencyIn,
          date,
        });
      }
      router.back();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo guardar el movimiento.");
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
        <Text style={styles.heading}>Nuevo movimiento</Text>

        {/* Type selector */}
        <Picker
          label="Tipo"
          options={["income", "expense", "exchange"] as TxType[]}
          value={txType}
          labelFor={label}
          onSelect={(v) => { setTxType(v); setError(null); }}
        />

        {error ? <Text style={styles.error}>{error}</Text> : null}

        {/* ---------- INCOME ---------- */}
        {txType === "income" && (
          <>
            <Picker label="Cuenta" options={accountOptions.map((a) => a.id)} value={accountId}
              labelFor={(id) => accountOptions.find((a) => a.id === id)?.label ?? id}
              onSelect={setAccountId} />
            <Picker label="Categoría" options={INCOME_CATEGORIES} value={category}
              labelFor={(v) => INCOME_CATEGORY_LABELS[v]} onSelect={setCategory} />
            {category === "other_payments" && <>
              <Text style={styles.label}>Detalle (opcional)</Text>
              <TextInput style={styles.input} placeholder="Describe este ingreso" placeholderTextColor={c.textMuted}
                value={incomeNotes} onChangeText={setIncomeNotes} />
            </>}
            <Text style={styles.label}>Monto</Text>
            <TextInput style={styles.input} placeholder="0.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={amount} onChangeText={setAmount} />
            {budgetOptions.length > 0 && (
              <Picker
                label="Período al que aplica (opcional)"
                options={["", ...budgetOptions.map((plan) => plan.plan_id)]}
                value={budgetPlanId}
                labelFor={(id) => {
                  if (!id) return "Usar la fecha del ingreso";
                  const plan = budgetOptions.find((item) => item.plan_id === id);
                  if (!plan) return id;
                  const period = plan.period_type === "monthly" ? "Mes completo" : plan.biweekly_period === 1 ? "Primera quincena" : "Segunda quincena";
                  return `${period} · ${String(plan.month).padStart(2, "0")}/${plan.year}`;
                }}
                onSelect={setBudgetPlanId}
              />
            )}
            <Text style={styles.label}>Fecha (AAAA-MM-DD)</Text>
            <TextInput style={styles.input} value={date} onChangeText={setDate} placeholderTextColor={c.textMuted} />
          </>
        )}

        {/* ---------- EXPENSE ---------- */}
        {txType === "expense" && (
          <>
            <Picker label="Cuenta" options={accountOptions.map((a) => a.id)} value={accountId}
              labelFor={(id) => accountOptions.find((a) => a.id === id)?.label ?? id}
              onSelect={setAccountId} />
            <View style={styles.sectionHeader}>
              <Text style={styles.label}>Categorías</Text>
              <Pressable style={styles.addButton} onPress={() => openCategoryCreator()} accessibilityLabel="Crear categoría principal">
                <Ionicons name="add-circle-outline" size={24} color={c.primaryLight} />
              </Pressable>
            </View>
            {parentCategories.length > 0 ? (
              <Picker
                label="Categoría principal"
                options={parentCategories.map((item) => item.category_id)}
                value={parentCategoryId}
                labelFor={(id) => parentCategories.find((item) => item.category_id === id)?.name ?? id}
                onSelect={(id) => {
                  const selected = parentCategories.find((item) => item.category_id === id);
                  setParentCategoryId(id);
                  setCategoryId(id);
                  setCategoryName(selected?.name ?? "");
                }}
              />
            ) : (
              <Text style={styles.helperText}>Todavía no hay categorías. Usa + para crear la primera.</Text>
            )}
            {parentCategoryId ? (
              <>
                <View style={styles.sectionHeader}>
                  <Text style={styles.label}>Subcategorías (opcional)</Text>
                  <Pressable style={styles.addButton} onPress={() => openCategoryCreator(parentCategoryId)} accessibilityLabel="Crear subcategoría">
                    <Ionicons name="add-circle-outline" size={24} color={c.primaryLight} />
                  </Pressable>
                </View>
                {subcategories.length > 0 ? (
                  <Picker
                    label="Elige una subcategoría"
                    options={subcategories.map((item) => item.category_id)}
                    value={categoryId !== parentCategoryId ? categoryId : ""}
                    labelFor={(id) => subcategories.find((item) => item.category_id === id)?.name ?? id}
                    onSelect={(id) => {
                      setCategoryId(id);
                      setCategoryName(subcategories.find((item) => item.category_id === id)?.name ?? "");
                    }}
                  />
                ) : (
                  <Text style={styles.helperText}>No hay subcategorías para esta categoría.</Text>
                )}
              </>
            ) : null}
            {categoryId ? (
              <View style={styles.notesGroup}>
                <Text style={styles.label}>Nota (opcional)</Text>
                <TextInput
                  style={styles.input}
                  placeholder="Agrega una nota para este gasto"
                  placeholderTextColor={c.textMuted}
                  value={description}
                  onChangeText={setDescription}
                />
              </View>
            ) : null}
            <Text style={styles.label}>Monto</Text>
            <TextInput style={styles.input} placeholder="0.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={amount} onChangeText={setAmount} />
            {budgetOptions.length > 0 && (
              <Picker
                label="Presupuesto (opcional)"
                options={["", ...budgetOptions.map((plan) => plan.plan_id)]}
                value={budgetPlanId}
                labelFor={(id) => {
                  if (id === "") return "Sin presupuesto";
                  const plan = budgetOptions.find((item) => item.plan_id === id);
                  if (!plan) return id;
                  const period = plan.period_type === "monthly" ? "Mes completo" : plan.biweekly_period === 1 ? "Primera quincena" : "Segunda quincena";
                  return `${period} · ${plan.month}/${plan.year}`;
                }}
                onSelect={setBudgetPlanId}
              />
            )}
            <Text style={styles.label}>Fecha (AAAA-MM-DD)</Text>
            <TextInput style={styles.input} value={date} onChangeText={setDate} placeholderTextColor={c.textMuted} />
          </>
        )}

        {/* ---------- EXCHANGE ---------- */}
        {txType === "exchange" && (
          <>
            <Picker label="Cuenta de origen (con fondos disponibles)" options={sourceAccountOptions.map((a) => a.id)} value={srcAccountId}
              labelFor={(id) => sourceAccountOptions.find((a) => a.id === id)?.label ?? id}
              onSelect={setSrcAccountId} />
            <Text style={styles.label}>Monto que sale</Text>
            <TextInput style={styles.input} placeholder="0.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={amount} onChangeText={setAmount} />
            <Picker label="Cuenta de destino" options={destinationAccountOptions.map((a) => a.id)} value={dstAccountId}
              labelFor={(id) => destinationAccountOptions.find((a) => a.id === id)?.label ?? id}
              onSelect={setDstAccountId} />
            <Text style={styles.label}>Monto que entra</Text>
            <TextInput style={styles.input} placeholder="0.00" placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad" value={amountIn} onChangeText={setAmountIn} />
            <Text style={styles.helperText}>La tasa de cambio se calcula a partir de los montos que salen y entran.</Text>
            <Text style={styles.label}>Fecha (AAAA-MM-DD)</Text>
            <TextInput style={styles.input} value={date} onChangeText={setDate} placeholderTextColor={c.textMuted} />
          </>
        )}

        <Pressable style={[styles.submitBtn, loading && styles.btnDisabled]} onPress={handleSubmit} disabled={loading}>
          {loading ? <ActivityIndicator color={c.onPrimary} /> : <Text style={styles.submitText}>Guardar</Text>}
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
  helperText: { color: c.textDim, fontSize: 12, marginBottom: 8 },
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
  notesGroup: {
    marginTop: 6,
    marginBottom: 4,
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: c.border,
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
  submitText: { color: c.onPrimary, fontWeight: "700", fontSize: 16 },
  cancelBtn: { padding: 15, alignItems: "center", marginTop: 8 },
  cancelText: { color: c.textMuted, fontSize: 15 },
  secondaryButton: { alignSelf: "flex-start", borderColor: c.primaryBorder, borderWidth: 1, borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, marginBottom: 10 },
  secondaryButtonText: { color: c.primaryLight, fontSize: 12, fontWeight: "600" },
  sectionHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: 4 },
  addButton: { padding: 4, marginBottom: 6 },
  error: { ...errorText, fontSize: 13, marginBottom: 12, textAlign: "center" },
});
