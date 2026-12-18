import { useState } from "react";
import Ionicons from "@expo/vector-icons/Ionicons";
import {
  ActivityIndicator,
  Modal,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { useAccounts, useCategories, useSavingsDashboard } from "@/features/finance/useFinance";
import { createSavingsGoal, depositToSavings, useSavingsForExpense, withdrawFromSavings } from "@/lib/api/client";
import { colors as c } from "@/lib/theme/tokens";
import { errorText, successText } from "@/lib/theme/sharedStyles";
import { caracasDate } from "@/lib/date";
import type { Currency, SavingsDashboardGoal } from "@/lib/api/types";

function fmt(n: number): string {
  return `$${n.toLocaleString("es-VE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function ProgressBar({ pct }: { pct: number }) {
  const clamped = Math.min(100, Math.max(0, pct));
  return (
    <View style={styles.progressTrack}>
      <View style={[styles.progressFill, { width: `${clamped}%` }]} />
    </View>
  );
}

function accountCurrency(account: { default_currencies: Currency[]; supported_currencies: Currency[] } | undefined): Currency | null {
  return account?.default_currencies[0] ?? account?.supported_currencies[0] ?? null;
}

function GoalCard({ goal, onMove, onSpend }: { goal: SavingsDashboardGoal; onMove: (goal: SavingsDashboardGoal, mode: "contribution" | "withdrawal") => void; onSpend: (goal: SavingsDashboardGoal) => void }) {
  return (
    <View style={styles.card}>
      <View style={styles.cardHeader}>
        <Text style={styles.goalMotive} numberOfLines={1}>{goal.motive}</Text>
        {goal.is_completed && (
          <View style={styles.completedBadge}>
            <Text style={styles.completedText}>Completada</Text>
          </View>
        )}
      </View>
      <ProgressBar pct={Number(goal.progress_pct)} />
      <View style={styles.cardRow}>
        <Text style={styles.goalStat}>
          <Text style={styles.statLabel}>Ahorrado </Text>
          <Text style={styles.statValue}>{fmt(Number(goal.deposited_usd))}</Text>
        </Text>
        <Text style={styles.goalStat}>
          <Text style={styles.statLabel}>Meta </Text>
          <Text style={styles.statValue}>{fmt(Number(goal.target_amount_usd))}</Text>
        </Text>
      </View>
      <Text style={styles.progressPct}>{Number(goal.progress_pct).toFixed(1)}% completado</Text>
      {Number(goal.expected_monthly_contribution) > 0 && (
        <Text style={styles.progressPct}>Aporte mensual sugerido: {fmt(Number(goal.expected_monthly_contribution))} USD</Text>
      )}
      {goal.deadline && (
        <Text style={styles.deadline}>Fecha límite: {goal.deadline}</Text>
      )}
      <View style={styles.goalActions}>
        <Pressable style={styles.iconBtn} onPress={() => onMove(goal, "contribution")} accessibilityLabel="Aportar fondos">
          <Ionicons name="arrow-down-circle-outline" size={24} color={c.income} />
        </Pressable>
        <Pressable style={styles.iconBtn} onPress={() => onMove(goal, "withdrawal")} accessibilityLabel="Retirar fondos">
          <Ionicons name="arrow-up-circle-outline" size={24} color={c.exchange} />
        </Pressable>
        {goal.is_completed && <Pressable style={styles.iconBtn} onPress={() => onSpend(goal)} accessibilityLabel="Marcar ahorro como gastado">
          <Ionicons name="checkmark-done-circle-outline" size={24} color={c.primaryLight} />
        </Pressable>}
      </View>
    </View>
  );
}

export default function SavingsScreen() {
  const { savingsDashboard, loading, error, refresh } = useSavingsDashboard();
  const { accounts, refresh: refreshAccounts } = useAccounts();
  const { categories } = useCategories();
  const [modalVisible, setModalVisible] = useState(false);
  const [motive, setMotive] = useState("");
  const [target, setTarget] = useState("");
  const [contribution, setContribution] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [moveGoal, setMoveGoal] = useState<SavingsDashboardGoal | null>(null);
  const [moveMode, setMoveMode] = useState<"contribution" | "withdrawal">("contribution");
  const [moveAmount, setMoveAmount] = useState("");
  const [moveAccountId, setMoveAccountId] = useState("");
  const [moveCurrency, setMoveCurrency] = useState<Currency>("USD");
  const [moving, setMoving] = useState(false);
  const [spendGoal, setSpendGoal] = useState<SavingsDashboardGoal | null>(null);
  const [spendAmount, setSpendAmount] = useState("");
  const [spendAccountId, setSpendAccountId] = useState("");
  const [spendCurrency, setSpendCurrency] = useState<Currency>("USD");
  const [spendCategory, setSpendCategory] = useState("");
  const [spending, setSpending] = useState(false);

  async function handleCreateGoal() {
    if (!motive.trim() || !target) { setFormError("Introduce el motivo y el monto objetivo."); return; }
    const monthlyContribution = contribution.trim() ? Number(contribution.replace(",", ".")) : 0;
    if (!Number.isFinite(monthlyContribution) || monthlyContribution < 0) {
      setFormError("Introduce un aporte mensual válido o deja el campo vacío.");
      return;
    }
    setSaving(true);
    setFormError(null);
    try {
      await createSavingsGoal({
        motive: motive.trim(),
        target_amount_usd: parseFloat(target.replace(",", ".")),
        expected_monthly_contribution: monthlyContribution,
      });
      setModalVisible(false);
      setMotive("");
      setTarget("");
      setContribution("");
      refresh();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "No se pudo crear la meta.");
    } finally {
      setSaving(false);
    }
  }

  async function handleMoveFunds() {
    if (!moveGoal || !moveAccountId || !moveAmount) { setFormError("Selecciona una cuenta e introduce el monto."); return; }
    setMoving(true); setFormError(null);
    try {
      const input = { goal_id: moveGoal.goal_id, account_id: moveAccountId, amount: parseFloat(moveAmount.replace(",", ".")), currency: moveCurrency, date: caracasDate() };
      if (moveMode === "contribution") await depositToSavings(input);
      else await withdrawFromSavings(input);
      setMoveGoal(null); setMoveAmount(""); refresh(); refreshAccounts();
    } catch (err) { setFormError(err instanceof Error ? err.message : "No se pudo actualizar la meta de ahorro."); }
    finally { setMoving(false); }
  }

  async function handleSpendSavings() {
    if (!spendGoal || !spendAccountId || !spendAmount || !spendCategory) {
      setFormError("Selecciona una cuenta, categoría e introduce el monto.");
      return;
    }
    setSpending(true); setFormError(null);
    try {
      await useSavingsForExpense({
        goal_id: spendGoal.goal_id,
        account_id: spendAccountId,
        category_name: spendCategory,
        amount: parseFloat(spendAmount.replace(",", ".")),
        currency: spendCurrency,
        date: caracasDate(),
        description: `Gasto de ahorro: ${spendGoal.motive}`,
        notes: `Meta gastada: ${spendGoal.motive}`,
      });
      setSpendGoal(null); setSpendAmount(""); setSpendCategory("");
      refresh(); refreshAccounts();
    } catch (err) { setFormError(err instanceof Error ? err.message : "No se pudo registrar el gasto del ahorro."); }
    finally { setSpending(false); }
  }

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={c.primaryLight} size="large" />
      </View>
    );
  }

  if (error || !savingsDashboard) {
    return (
      <View style={styles.center}>
        <Text style={styles.errorText}>{error ?? "No se pudieron cargar los ahorros"}</Text>
        <Pressable style={styles.retryBtn} onPress={refresh}>
          <Text style={styles.retryText}>Reintentar</Text>
        </Pressable>
      </View>
    );
  }

  const { goals } = savingsDashboard;
  const completedCount = goals.filter((goal) => goal.is_completed).length;
  const activeCount = goals.filter((goal) => !goal.is_completed && Number(goal.deposited_usd) > 0).length;
  const pendingCount = goals.length - completedCount - activeCount;

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={loading} onRefresh={() => { void refresh(); void refreshAccounts(); }} tintColor={c.primaryLight} colors={[c.primaryLight]} />}>
        <Text style={styles.heading}>Ahorros</Text>

        {/* Summary row */}
        <View style={styles.summaryRow}>
          <View style={styles.summaryCard}>
            <Text style={styles.summaryLabel}>Completadas</Text>
            <Text style={styles.summaryValue}>{completedCount}</Text>
          </View>
          <View style={styles.summaryCard}>
            <Text style={styles.summaryLabel}>Activas</Text>
            <Text style={styles.summaryValue}>{activeCount}</Text>
          </View>
          <View style={styles.summaryCard}>
            <Text style={styles.summaryLabel}>Por comenzar</Text>
            <Text style={styles.summaryValue}>{pendingCount}</Text>
          </View>
        </View>

        {/* Goals */}
        <Text style={styles.sectionTitle}>Metas</Text>
        {goals.length === 0 ? (
          <Text style={styles.emptyText}>Todavía no tienes metas de ahorro. Pulsa + para crear una.</Text>
        ) : (
          goals.map((g) => <GoalCard key={g.goal_id} goal={g} onSpend={(goal) => { setSpendGoal(goal); setSpendAmount(String(goal.deposited_usd)); setSpendAccountId(""); setSpendCurrency("USD"); setSpendCategory(categories[0]?.name ?? ""); setFormError(null); }} onMove={(goal, mode) => { setMoveGoal(goal); setMoveMode(mode); setMoveAccountId(""); setMoveCurrency("USD"); setMoveAmount(""); setFormError(null); }} />)
        )}
      </ScrollView>

      {/* FAB */}
      <Pressable style={styles.fab} onPress={() => setModalVisible(true)}>
        <Text style={styles.fabText}>+</Text>
      </Pressable>

      {/* New goal modal */}
      <Modal visible={modalVisible} transparent animationType="slide" onRequestClose={() => setModalVisible(false)}>
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>Nueva meta de ahorro</Text>

            {formError ? <Text style={styles.formError}>{formError}</Text> : null}

            <Text style={styles.label}>Motivo</Text>
            <TextInput
              style={styles.input}
              placeholder="Ej. Fondo de emergencia, computadora"
              placeholderTextColor={c.textMuted}
              value={motive}
              onChangeText={setMotive}
            />

            <Text style={styles.label}>Monto objetivo (USD)</Text>
            <TextInput
              style={styles.input}
              placeholder="1000.00"
              placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad"
              value={target}
              onChangeText={setTarget}
            />

            <Text style={styles.label}>Aporte mensual sugerido (USD, opcional)</Text>
            <TextInput
              style={styles.input}
              placeholder="0.00"
              placeholderTextColor={c.textMuted}
              keyboardType="decimal-pad"
              value={contribution}
              onChangeText={setContribution}
            />

            <View style={styles.modalActions}>
              <Pressable style={styles.cancelBtn} onPress={() => setModalVisible(false)}>
                <Text style={styles.cancelText}>Cancelar</Text>
              </Pressable>
              <Pressable style={[styles.saveBtn, saving && styles.btnDisabled]} onPress={handleCreateGoal} disabled={saving}>
                {saving ? <ActivityIndicator color={c.onPrimary} size="small" /> : <Text style={styles.saveBtnText}>Guardar</Text>}
              </Pressable>
            </View>
          </View>
        </View>
      </Modal>

      <Modal visible={Boolean(moveGoal)} transparent animationType="slide" onRequestClose={() => setMoveGoal(null)}>
        <View style={styles.modalOverlay}><View style={styles.modalCard}>
          <Text style={styles.modalTitle}>{moveMode === "contribution" ? "Aportar fondos" : "Retirar fondos"}</Text>
          {formError ? <Text style={styles.formError}>{formError}</Text> : null}
          <Text style={styles.label}>{moveMode === "contribution" ? "Cuenta de origen" : "Cuenta destino"}</Text>
          <ScrollView horizontal style={styles.accountRow}>
            {accounts.map((account) => <Pressable key={account.account_id} style={[styles.accountChip, moveAccountId === account.account_id && styles.accountChipActive]} onPress={() => { setMoveAccountId(account.account_id); const currency = accountCurrency(account); if (currency) setMoveCurrency(currency); }}><Text style={styles.currencyText}>{account.name} ({accountCurrency(account) ?? "cuenta"})</Text></Pressable>)}
          </ScrollView>
          <Text style={styles.helper}>Moneda de la cuenta: {moveCurrency}</Text>
          <Text style={styles.label}>Monto</Text><TextInput style={styles.input} keyboardType="decimal-pad" value={moveAmount} onChangeText={setMoveAmount} placeholder="0.00" placeholderTextColor={c.textMuted} />
          <View style={styles.modalActions}><Pressable style={styles.cancelBtn} onPress={() => setMoveGoal(null)}><Text style={styles.cancelText}>Cancelar</Text></Pressable><Pressable style={styles.saveBtn} onPress={handleMoveFunds} disabled={moving}>{moving ? <ActivityIndicator color={c.onPrimary} /> : <Text style={styles.saveBtnText}>Guardar</Text>}</Pressable></View>
        </View></View>
      </Modal>

      <Modal visible={Boolean(spendGoal)} transparent animationType="slide" onRequestClose={() => setSpendGoal(null)}>
        <View style={styles.modalOverlay}><View style={styles.modalCard}>
          <Text style={styles.modalTitle}>Marcar ahorro como gastado</Text>
          <Text style={styles.helper}>{spendGoal?.motive ?? ""}</Text>
          {formError ? <Text style={styles.formError}>{formError}</Text> : null}
          <Text style={styles.label}>Cuenta donde se registra el gasto</Text>
          <ScrollView horizontal style={styles.accountRow}>{accounts.map((account) => <Pressable key={account.account_id} style={[styles.accountChip, spendAccountId === account.account_id && styles.accountChipActive]} onPress={() => { setSpendAccountId(account.account_id); const currency = accountCurrency(account); if (currency) setSpendCurrency(currency); }}><Text style={styles.currencyText}>{account.name} ({accountCurrency(account) ?? "cuenta"})</Text></Pressable>)}</ScrollView>
          <Text style={styles.helper}>Moneda de la cuenta: {spendCurrency}</Text>
          <Text style={styles.label}>Categoría del gasto</Text>
          <ScrollView horizontal style={styles.accountRow}>{categories.map((category) => <Pressable key={category.category_id} style={[styles.accountChip, spendCategory === category.name && styles.accountChipActive]} onPress={() => setSpendCategory(category.name)}><Text style={styles.currencyText}>{category.name}</Text></Pressable>)}</ScrollView>
          <Text style={styles.label}>Monto</Text><TextInput style={styles.input} keyboardType="decimal-pad" value={spendAmount} onChangeText={setSpendAmount} placeholder="0.00" placeholderTextColor={c.textMuted} />
          <View style={styles.modalActions}><Pressable style={styles.cancelBtn} onPress={() => setSpendGoal(null)}><Text style={styles.cancelText}>Cancelar</Text></Pressable><Pressable style={styles.saveBtn} onPress={handleSpendSavings} disabled={spending}>{spending ? <ActivityIndicator color={c.onPrimary} /> : <Text style={styles.saveBtnText}>Confirmar gasto</Text>}</Pressable></View>
        </View></View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center", gap: 12 },
  content: { padding: 20, paddingBottom: 100 },
  heading: { fontSize: 22, fontWeight: "700", color: c.textWhite, marginBottom: 16 },
  summaryRow: { flexDirection: "row", gap: 10, marginBottom: 20 },
  summaryCard: { flex: 1, backgroundColor: c.bg2, borderRadius: 12, padding: 14, alignItems: "center" },
  summaryLabel: { color: c.textMuted, fontSize: 11, marginBottom: 4 },
  summaryValue: { color: c.savings, fontWeight: "700", fontSize: 16 },
  sectionTitle: { color: c.textSoft, fontSize: 14, fontWeight: "600", marginBottom: 12, textTransform: "uppercase", letterSpacing: 0.5 },
  card: { backgroundColor: c.bg2, borderRadius: 14, padding: 16, marginBottom: 12, borderWidth: 1, borderColor: c.border },
  cardHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 10 },
  goalMotive: { color: c.text, fontWeight: "600", fontSize: 15, flex: 1 },
  completedBadge: { backgroundColor: c.incomeBg, borderRadius: 12, paddingHorizontal: 8, paddingVertical: 3, marginLeft: 8 },
  completedText: { ...successText, fontSize: 11 },
  progressTrack: { height: 6, backgroundColor: c.surface, borderRadius: 3, overflow: "hidden", marginBottom: 10 },
  progressFill: { height: 6, backgroundColor: c.savings, borderRadius: 3 },
  cardRow: { flexDirection: "row", justifyContent: "space-between" },
  goalStat: { fontSize: 13 },
  statLabel: { color: c.textMuted },
  statValue: { color: c.text, fontWeight: "600" },
  progressPct: { color: c.textMuted, fontSize: 12, marginTop: 6 },
  deadline: { color: c.exchange, fontSize: 12, marginTop: 4 },
  emptyText: { color: c.textMuted, textAlign: "center", marginTop: 32 },
  errorText,
  retryBtn: { marginTop: 12, paddingHorizontal: 20, paddingVertical: 8, backgroundColor: c.bg2, borderRadius: 8 },
  retryText: { color: c.text },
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
    elevation: 8,
  },
  fabText: { color: c.onPrimary, fontSize: 28, lineHeight: 32 },
  modalOverlay: { flex: 1, backgroundColor: "rgba(0,0,0,0.6)", justifyContent: "flex-end" },
  modalCard: { backgroundColor: c.modalBg, borderTopLeftRadius: 20, borderTopRightRadius: 20, padding: 24, paddingBottom: 40 },
  modalTitle: { color: c.textWhite, fontSize: 18, fontWeight: "700", marginBottom: 16 },
  label: { color: c.textMuted, fontSize: 13, marginBottom: 6 },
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
  modalActions: { flexDirection: "row", gap: 12, marginTop: 4 },
  cancelBtn: { flex: 1, padding: 13, alignItems: "center", borderRadius: 8, backgroundColor: c.bg2 },
  cancelText: { color: c.textMuted, fontWeight: "600" },
  saveBtn: { flex: 1, padding: 13, alignItems: "center", borderRadius: 8, backgroundColor: c.primary },
  saveBtnText: { color: c.onPrimary, fontWeight: "700" },
  btnDisabled: { opacity: 0.6 },
  formError: { ...errorText, fontSize: 13, marginBottom: 12 },
  goalActions: { flexDirection: "row", gap: 8, marginTop: 12 },
  iconBtn: { backgroundColor: c.primaryDim, borderRadius: 20, width: 40, height: 40, alignItems: "center", justifyContent: "center" },
  accountRow: { flexDirection: "row", marginBottom: 10 },
  accountChip: { backgroundColor: c.bg2, borderRadius: 8, borderWidth: 1, borderColor: c.border, padding: 8, marginRight: 8 },
  accountChipActive: { backgroundColor: c.primaryDim, borderColor: c.primaryBorder },
  currencyText: { color: c.text, fontSize: 12 },
  helper: { color: c.textMuted, fontSize: 12, marginBottom: 10 },
});
