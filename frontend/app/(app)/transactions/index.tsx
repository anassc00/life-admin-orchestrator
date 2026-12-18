import { label } from "@/lib/labels";
import * as React from "react";
import { ActivityIndicator, FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import { Modal, ScrollView, TextInput } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";

import { getBudgetPlan, getBudgetPlans, editTransaction } from "@/lib/api/client";
import { useAccounts, useCategories, useTransactions } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";
import type { Transaction } from "@/lib/api/types";
import type { BudgetPlanDetail, BudgetPlanSummary } from "@/lib/api/types";

const MONTH_NAMES = [
  "Ene", "Feb", "Mar", "Abr", "May", "Jun",
  "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
];

function fmtDate(iso: string): string {
  const d = new Date(iso);
  return `${MONTH_NAMES[d.getUTCMonth()]} ${d.getUTCDate()}`;
}

function fmtAmount(tx: Transaction): string {
  const prefix = tx.type === "income" || tx.type === "savings_withdrawal" ? "+" : tx.type === "expense" || tx.type === "savings" ? "−" : "";
  return `${prefix}${Math.abs(tx.amount).toLocaleString("es-VE", { minimumFractionDigits: 2 })} ${tx.currency}`;
}

function usdEquivalent(tx: Transaction): number | null {
  if (typeof tx.amount_usd === "number" && Number.isFinite(tx.amount_usd)) {
    return Math.abs(tx.amount_usd);
  }

  // Compatibility fallback for older income/expense rows created before the
  // immutable USD snapshot was added to the transaction response.
  if (tx.type === "exchange_in" || tx.type === "exchange_out" || tx.type === "exchange") {
    return null;
  }
  if (tx.currency === "USD" || tx.currency === "USDT") return Math.abs(tx.amount);
  if (tx.currency === "VES" && tx.exchange_rate && tx.exchange_rate > 0) {
    return Math.abs(tx.amount) / tx.exchange_rate;
  }
  return null;
}

function fmtUsdEquivalent(tx: Transaction): string | null {
  const equivalent = usdEquivalent(tx);
  return equivalent === null
    ? null
    : `≈ ${equivalent.toLocaleString("es-VE", { minimumFractionDigits: 2, maximumFractionDigits: 4 })} USD`;
}

function amountColor(type: Transaction["type"]): string {
  if (type === "income" || type === "savings_withdrawal") return c.income;
  if (type === "expense" || type === "savings") return c.expense;
  return c.exchange;
}

function expenseCategoryTitle(item: Transaction, categories: ReturnType<typeof useCategories>["categories"]): string | null {
  if (item.type !== "expense" || !item.category_id) return null;
  const category = categories.find((candidate) => candidate.category_id === item.category_id);
  if (!category) return null;
  const parent = category.parent_category_id
    ? categories.find((candidate) => candidate.category_id === category.parent_category_id)
    : null;
  return parent ? `${parent.name} · ${category.name}` : category.name;
}

function savingsGoalTitle(item: Transaction): string | null {
  if (item.type !== "savings" && item.type !== "savings_withdrawal") return null;
  return item.notes?.replace(/^Savings deposit:\s*/i, "Aporte a ahorro: ").replace(/^Savings withdrawal:\s*/i, "Retiro de ahorro: ") ?? null;
}

function TransactionRow({ item, categories, onPress }: { item: Transaction; categories: ReturnType<typeof useCategories>["categories"]; onPress: () => void }) {
  const usd = fmtUsdEquivalent(item);
  const title = expenseCategoryTitle(item, categories)
    || savingsGoalTitle(item)
    || item.description
    || (item.category === "other_payments" && item.notes ? item.notes : null)
    || (item.category ? label(item.category) : label(item.type));
  return (
    <Pressable style={styles.row} onPress={onPress}>
      <View style={styles.rowLeft}>
        <Text style={styles.desc} numberOfLines={1}>
          {title}
        </Text>
        <Text style={styles.date}>{fmtDate(item.date)}</Text>
      </View>
      <View style={styles.amountBlock}>
        <Text style={[styles.amount, { color: amountColor(item.type) }]}>{fmtAmount(item)}</Text>
        {usd ? <Text style={styles.usdAmount}>{usd}</Text> : null}
      </View>
    </Pressable>
  );
}

function budgetLabel(plan: BudgetPlanSummary): string {
  const period = plan.period_type === "biweekly"
    ? `${plan.biweekly_period === 1 ? "Primera" : "Segunda"} quincena`
    : "Mensual";
  return `${period} · ${String(plan.month).padStart(2, "0")}/${plan.year}`;
}

function normalizeNote(note: string | null | undefined): string {
  return (note ?? "").trim().toLocaleLowerCase().replace(/\s+/g, " ");
}

function transactionNote(item: Transaction): string {
  return item.notes?.trim() || item.description?.trim() || "";
}

function plannedItemLabel(item: BudgetPlanDetail["items"][number], categories: ReturnType<typeof useCategories>["categories"]): string {
  const category = categories.find((candidate) => candidate.category_id === item.category_id);
  if (!category) return item.notes || "Partida";
  const parent = category.parent_category_id
    ? categories.find((candidate) => candidate.category_id === category.parent_category_id)
    : null;
  const categoryLabel = parent ? `${category.name}` : category.name;
  return item.notes ? `${categoryLabel} · ${item.notes}` : categoryLabel;
}

function movementType(item: Transaction): string {
  if (item.type === "income") return "Ingreso";
  if (item.type === "expense") return "Gasto";
  if (item.type === "savings") return "Aporte a ahorro";
  if (item.type === "savings_withdrawal") return "Retiro de ahorro";
  if (item.type === "exchange_in") return "Entrada por intercambio";
  if (item.type === "exchange_out") return "Salida por intercambio";
  return "Movimiento";
}

export default function TransactionsScreen() {
  const router = useRouter();
  const { transactionId } = useLocalSearchParams<{ transactionId?: string }>();
  const { transactions, loading, loadingMore, hasMore, error, refresh, loadMore } = useTransactions(50);
  const { categories } = useCategories();
  const { accounts } = useAccounts();
  const [plans, setPlans] = React.useState<BudgetPlanSummary[]>([]);
  const [selected, setSelected] = React.useState<Transaction | null>(null);
  const [selectedPlan, setSelectedPlan] = React.useState<string>("");
  const [selectedAccountId, setSelectedAccountId] = React.useState<string>("");
  const [selectedPlannedItem, setSelectedPlannedItem] = React.useState<string>("");
  const [selectedPlanItems, setSelectedPlanItems] = React.useState<BudgetPlanDetail["items"]>([]);
  const [password, setPassword] = React.useState("");
  const [editAmount, setEditAmount] = React.useState("");
  const [editDate, setEditDate] = React.useState("");
  const [editNotes, setEditNotes] = React.useState("");
  const [saving, setSaving] = React.useState(false);
  const [modalError, setModalError] = React.useState<string | null>(null);

  React.useEffect(() => {
    getBudgetPlans().then(setPlans).catch(() => setPlans([]));
  }, []);

  function openMovement(item: Transaction) {
    setSelected(item);
    setSelectedAccountId(item.account_id);
    setSelectedPlan(item.budget_plan_id ?? "");
    setSelectedPlannedItem(item.planned_item_id ?? "");
    setSelectedPlanItems([]);
    setPassword("");
    setEditAmount(String(item.amount));
    setEditDate(item.date);
    setEditNotes(item.notes ?? "");
    setModalError(null);
  }

  React.useEffect(() => {
    const requestedId = Array.isArray(transactionId) ? transactionId[0] : transactionId;
    if (!requestedId || !transactions.length) return;
    const target = transactions.find((item) => item.transaction_id === requestedId);
    if (target) openMovement(target);
  }, [transactionId, transactions]);

  React.useEffect(() => {
    if (!selected || selected.type !== "expense" || !selectedPlan) {
      setSelectedPlanItems([]);
      return;
    }
    const plan = plans.find((candidate) => candidate.plan_id === selectedPlan);
    if (!plan) return;
    void getBudgetPlan(plan.year, plan.month, plan.period_type, plan.biweekly_period as 1 | 2 | undefined)
      .then((detail) => {
        const selectedNote = normalizeNote(transactionNote(selected));
        const compatible = detail.items.filter((item) => item.category_id === selected.category_id && normalizeNote(item.notes) === selectedNote);
        setSelectedPlanItems(compatible);
        if (selected.planned_item_id && compatible.some((item) => item.item_id === selected.planned_item_id)) {
          setSelectedPlannedItem(selected.planned_item_id);
          return;
        }
        setSelectedPlannedItem(compatible[0]?.item_id ?? "");
      })
      .catch(() => setSelectedPlanItems([]));
  }, [plans, selected, selectedPlan]);

  async function saveIncomeEdit() {
    if (!selected || selected.type !== "income") return;
    const amount = Number(editAmount.replace(",", "."));
    if (!password.trim()) { setModalError("Introduce tu contraseña para confirmar el cambio."); return; }
    if (!Number.isFinite(amount) || amount <= 0 || !editDate.trim()) {
      setModalError("Introduce un monto y una fecha válidos.");
      return;
    }
    setSaving(true);
    setModalError(null);
    try {
      await editTransaction({
        transaction_id: selected.transaction_id,
        password,
        amount,
        date: editDate,
        notes: editNotes.trim() || null,
        budget_plan_id: selectedPlan || null,
      });
      setSelected(null);
      await refresh();
    } catch (err) {
      setModalError(err instanceof Error ? err.message : "No se pudo editar el ingreso.");
    } finally {
      setSaving(false);
    }
  }

  async function saveBudgetAssignment() {
    if (!selected) return;
    if (!password.trim()) { setModalError("Introduce tu contraseña para confirmar el cambio."); return; }
    if (selectedPlan && selectedPlanItems.length > 0 && !selectedPlannedItem) {
      setModalError("Selecciona la partida exacta del presupuesto antes de guardar.");
      return;
    }
    setSaving(true);
    setModalError(null);
    try {
      await editTransaction({ transaction_id: selected.transaction_id, password, account_id: selectedAccountId, budget_plan_id: selectedPlan || null, planned_item_id: selectedPlan ? (selectedPlannedItem || null) : null, notes: editNotes.trim() || selected.notes || selected.description || null });
      setSelected(null);
      await refresh();
    } catch (err) {
      setModalError(err instanceof Error ? err.message : "No se pudo actualizar el presupuesto.");
    } finally {
      setSaving(false);
    }
  }

  const account = selected ? accounts.find((item) => item.account_id === selected.account_id) : undefined;
  const categoryTitle = selected ? expenseCategoryTitle(selected, categories) : null;
  const selectedBudget = selectedPlan ? plans.find((plan) => plan.plan_id === selectedPlan) : undefined;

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
          data={transactions}
          keyExtractor={(t) => t.transaction_id}
          renderItem={({ item }) => <TransactionRow item={item} categories={categories} onPress={() => openMovement(item)} />}
          contentContainerStyle={styles.list}
          ListHeaderComponent={<Text style={styles.heading}>Movimientos</Text>}
          ListEmptyComponent={
            <Text style={styles.emptyText}>Todavía no hay movimientos.</Text>
          }
          onRefresh={refresh}
          refreshing={loading}
          onEndReached={() => void loadMore()}
          onEndReachedThreshold={0.7}
          ListFooterComponent={loadingMore ? <ActivityIndicator color={c.primaryLight} style={styles.footer} /> : hasMore ? null : <Text style={styles.endOfList}>No hay más movimientos.</Text>}
          ItemSeparatorComponent={() => <View style={styles.separator} />}
        />
      )}

      <Modal visible={selected !== null} transparent animationType="slide" onRequestClose={() => setSelected(null)}>
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <ScrollView contentContainerStyle={styles.modalContent}>
              <View style={styles.modalHeader}>
                <Text style={styles.modalTitle}>Detalle del movimiento</Text>
                <Pressable onPress={() => setSelected(null)}><Text style={styles.close}>×</Text></Pressable>
              </View>
              {selected ? <>
                <Text style={styles.detailLabel}>Tipo</Text><Text style={styles.detailValue}>{movementType(selected)}</Text>
                <Text style={styles.detailLabel}>Fecha</Text><Text style={styles.detailValue}>{selected.date}</Text>
                <Text style={styles.detailLabel}>Cuenta</Text><Text style={styles.detailValue}>{account?.name ?? "No disponible"}</Text>
                <Text style={styles.detailLabel}>Monto</Text><Text style={styles.detailValue}>{fmtAmount(selected)}</Text>
                {fmtUsdEquivalent(selected) ? <><Text style={styles.detailLabel}>Equivalente en USD</Text><Text style={styles.detailValue}>{fmtUsdEquivalent(selected)}</Text></> : null}
                {selected.exchange_rate ? <><Text style={styles.detailLabel}>Tasa</Text><Text style={styles.detailValue}>{selected.exchange_rate}</Text></> : null}
                {categoryTitle ? <><Text style={styles.detailLabel}>Categoría</Text><Text style={styles.detailValue}>{categoryTitle}</Text></> : null}
                {selected.description ? <><Text style={styles.detailLabel}>Descripción</Text><Text style={styles.detailValue}>{selected.description}</Text></> : null}
                {selected.notes ? <><Text style={styles.detailLabel}>Nota</Text><Text style={styles.detailValue}>{selected.notes}</Text></> : null}
                {selected.type === "income" ? <>
                  <Text style={styles.detailLabel}>Editar monto</Text>
                  <TextInput style={styles.editInput} keyboardType="decimal-pad" value={editAmount} onChangeText={setEditAmount} />
                  <Text style={styles.detailLabel}>Editar fecha</Text>
                  <TextInput style={styles.editInput} value={editDate} onChangeText={setEditDate} placeholder="AAAA-MM-DD" placeholderTextColor={c.textMuted} />
                  <Text style={styles.detailLabel}>Nota</Text>
                  <TextInput style={styles.editInput} value={editNotes} onChangeText={setEditNotes} placeholder="Nota (opcional)" placeholderTextColor={c.textMuted} />
                  <Text style={styles.detailLabel}>Período al que aplica</Text>
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.planRow}>
                    <Pressable style={[styles.planChip, !selectedPlan && styles.planChipActive]} onPress={() => setSelectedPlan("")}><Text style={styles.planText}>Usar fecha real</Text></Pressable>
                    {plans.map((plan) => <Pressable key={plan.plan_id} style={[styles.planChip, selectedPlan === plan.plan_id && styles.planChipActive]} onPress={() => setSelectedPlan(plan.plan_id)}><Text style={styles.planText}>{budgetLabel(plan)}</Text></Pressable>)}
                  </ScrollView>
                  {modalError ? <Text style={styles.error}>{modalError}</Text> : null}
                  <TextInput style={styles.passwordInput} placeholder="Contraseña para confirmar" placeholderTextColor={c.textMuted} secureTextEntry value={password} onChangeText={setPassword} />
                  <Pressable style={styles.saveButton} disabled={saving} onPress={saveIncomeEdit}><Text style={styles.saveText}>{saving ? "Guardando…" : "Guardar cambios"}</Text></Pressable>
                </> : selected.type === "expense" ? <>
                  <Text style={styles.detailLabel}>Cuenta desde donde sale el dinero</Text>
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.planRow}>
                    {accounts.filter((accountOption) => accountOption.supported_currencies.includes(selected.currency as "VES" | "USD" | "USDT")).map((accountOption) => <Pressable key={accountOption.account_id} style={[styles.planChip, selectedAccountId === accountOption.account_id && styles.planChipActive]} onPress={() => setSelectedAccountId(accountOption.account_id)}><Text style={styles.planText}>{accountOption.name}</Text></Pressable>)}
                  </ScrollView>
                  <Text style={styles.detailLabel}>Presupuesto asignado</Text>
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.planRow}>
                    <Pressable style={[styles.planChip, !selectedPlan && styles.planChipActive]} onPress={() => setSelectedPlan("")}><Text style={styles.planText}>Sin presupuesto</Text></Pressable>
                    {plans.map((plan) => <Pressable key={plan.plan_id} style={[styles.planChip, selectedPlan === plan.plan_id && styles.planChipActive]} onPress={() => setSelectedPlan(plan.plan_id)}><Text style={styles.planText}>{budgetLabel(plan)}</Text></Pressable>)}
                  </ScrollView>
                  {selectedBudget ? <Text style={styles.assigned}>{budgetLabel(selectedBudget)}</Text> : null}
                  {selectedBudget && selectedPlanItems.length > 0 ? <>
                    <Text style={styles.detailLabel}>Partida del presupuesto</Text>
                    <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.planRow}>
                      {selectedPlanItems.map((item) => <Pressable key={item.item_id} style={[styles.planChip, selectedPlannedItem === item.item_id && styles.planChipActive]} onPress={() => setSelectedPlannedItem(item.item_id)}><Text style={styles.planText}>{plannedItemLabel(item, categories)}</Text></Pressable>)}
                    </ScrollView>
                  </> : selectedBudget ? <Text style={styles.helper}>Se registrará automáticamente como gasto no planificado: “{transactionNote(selected)}”.</Text> : null}
                  <TextInput style={styles.passwordInput} placeholder="Contraseña para confirmar" placeholderTextColor={c.textMuted} secureTextEntry value={password} onChangeText={setPassword} />
                  {modalError ? <Text style={styles.error}>{modalError}</Text> : null}
                  <Pressable style={styles.saveButton} disabled={saving} onPress={saveBudgetAssignment}><Text style={styles.saveText}>{saving ? "Guardando…" : "Guardar presupuesto"}</Text></Pressable>
                </> : null}
              </> : null}
            </ScrollView>
          </View>
        </View>
      </Modal>

      {/* FAB: new transaction */}
      <Pressable
        style={styles.fab}
        onPress={() => router.push("/(app)/transactions/new")}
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
  row: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingVertical: 12,
  },
  rowLeft: { flex: 1, marginRight: 12 },
  desc: { color: c.text, fontWeight: "500", fontSize: 15 },
  date: { color: c.textMuted, fontSize: 12, marginTop: 2 },
  amountBlock: { alignItems: "flex-end" },
  amount: { fontWeight: "700", fontSize: 15 },
  usdAmount: { color: c.textMuted, fontSize: 12, marginTop: 3 },
  separator: { height: 1, backgroundColor: c.border },
  footer: { paddingVertical: 18 },
  endOfList: { color: c.textMuted, textAlign: "center", paddingVertical: 18 },
  emptyText: { color: c.textMuted, textAlign: "center", marginTop: 40 },
  errorText,
  retryBtn: { marginTop: 12, paddingHorizontal: 20, paddingVertical: 8, backgroundColor: c.bg2, borderRadius: 8 },
  retryText: { color: c.text },
  modalBackdrop: { flex: 1, backgroundColor: "rgba(0,0,0,0.65)", justifyContent: "flex-end" },
  modalCard: { maxHeight: "88%", backgroundColor: c.bg2, borderTopLeftRadius: 24, borderTopRightRadius: 24 },
  modalContent: { padding: 22, paddingBottom: 36 },
  modalHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 12 },
  modalTitle: { color: c.textWhite, fontSize: 21, fontWeight: "700" },
  close: { color: c.textMuted, fontSize: 32, lineHeight: 32 },
  detailLabel: { color: c.textMuted, fontSize: 12, marginTop: 11 },
  detailValue: { color: c.text, fontSize: 15, marginTop: 2 },
  planRow: { marginTop: 8 },
  planChip: { paddingHorizontal: 12, paddingVertical: 9, borderRadius: 18, backgroundColor: c.bg1, marginRight: 8 },
  planChipActive: { backgroundColor: c.primary },
  planText: { color: c.text },
  assigned: { color: c.primaryLight, fontSize: 12, marginTop: 8 },
  passwordInput: { marginTop: 16, backgroundColor: c.bg1, borderRadius: 10, padding: 12, color: c.text, borderWidth: 1, borderColor: c.border },
  editInput: { marginTop: 6, backgroundColor: c.bg1, borderRadius: 10, padding: 12, color: c.text, borderWidth: 1, borderColor: c.border },
  saveButton: { marginTop: 14, backgroundColor: c.primary, padding: 13, borderRadius: 10, alignItems: "center" },
  saveText: { color: c.onPrimary, fontWeight: "700" },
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
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 6,
    elevation: 8,
  },
  fabText: { color: c.onPrimary, fontSize: 28, lineHeight: 32 },
});
