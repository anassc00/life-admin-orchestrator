import { useState } from "react";
import {
  ActivityIndicator,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { useSavingsDashboard } from "@/features/finance/useFinance";
import { createSavingsGoal } from "@/lib/api/client";
import { colors as c } from "@/lib/theme/tokens";
import type { SavingsDashboardGoal } from "@/lib/api/types";

function fmt(n: number): string {
  return `$${n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function ProgressBar({ pct }: { pct: number }) {
  const clamped = Math.min(100, Math.max(0, pct));
  return (
    <View style={styles.progressTrack}>
      <View style={[styles.progressFill, { width: `${clamped}%` }]} />
    </View>
  );
}

function GoalCard({ goal }: { goal: SavingsDashboardGoal }) {
  return (
    <View style={styles.card}>
      <View style={styles.cardHeader}>
        <Text style={styles.goalMotive} numberOfLines={1}>{goal.motive}</Text>
        {goal.is_completed && (
          <View style={styles.completedBadge}>
            <Text style={styles.completedText}>Done</Text>
          </View>
        )}
      </View>
      <ProgressBar pct={Number(goal.progress_pct)} />
      <View style={styles.cardRow}>
        <Text style={styles.goalStat}>
          <Text style={styles.statLabel}>Saved </Text>
          <Text style={styles.statValue}>{fmt(Number(goal.deposited_usd))}</Text>
        </Text>
        <Text style={styles.goalStat}>
          <Text style={styles.statLabel}>Target </Text>
          <Text style={styles.statValue}>{fmt(Number(goal.target_amount_usd))}</Text>
        </Text>
      </View>
      <Text style={styles.progressPct}>{Number(goal.progress_pct).toFixed(1)}% complete</Text>
      {Number(goal.expected_monthly_contribution) > 0 && (
        <Text style={styles.progressPct}>Aporte mensual sugerido: {fmt(Number(goal.expected_monthly_contribution))} USD</Text>
      )}
      {goal.deadline && (
        <Text style={styles.deadline}>Due: {goal.deadline}</Text>
      )}
    </View>
  );
}

export default function SavingsScreen() {
  const { savingsDashboard, loading, error, refresh } = useSavingsDashboard();
  const [modalVisible, setModalVisible] = useState(false);
  const [motive, setMotive] = useState("");
  const [target, setTarget] = useState("");
  const [contribution, setContribution] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  async function handleCreateGoal() {
    if (!motive.trim() || !target) { setFormError("Motive and target amount are required."); return; }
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
        target_amount_usd: parseFloat(target),
        expected_monthly_contribution: monthlyContribution,
      });
      setModalVisible(false);
      setMotive("");
      setTarget("");
      setContribution("");
      refresh();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Failed to create goal.");
    } finally {
      setSaving(false);
    }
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
        <Text style={styles.errorText}>{error ?? "Failed to load savings"}</Text>
        <Pressable style={styles.retryBtn} onPress={refresh}>
          <Text style={styles.retryText}>Retry</Text>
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
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.heading}>Savings</Text>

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
        <Text style={styles.sectionTitle}>Goals</Text>
        {goals.length === 0 ? (
          <Text style={styles.emptyText}>No savings goals yet. Tap + to create one.</Text>
        ) : (
          goals.map((g) => <GoalCard key={g.goal_id} goal={g} />)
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
            <Text style={styles.modalTitle}>New savings goal</Text>

            {formError ? <Text style={styles.formError}>{formError}</Text> : null}

            <Text style={styles.label}>Motive</Text>
            <TextInput
              style={styles.input}
              placeholder="e.g. Emergency fund, Laptop"
              placeholderTextColor={c.textMuted}
              value={motive}
              onChangeText={setMotive}
            />

            <Text style={styles.label}>Target amount (USD)</Text>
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
                <Text style={styles.cancelText}>Cancel</Text>
              </Pressable>
              <Pressable style={[styles.saveBtn, saving && styles.btnDisabled]} onPress={handleCreateGoal} disabled={saving}>
                {saving ? <ActivityIndicator color="#fff" size="small" /> : <Text style={styles.saveBtnText}>Save</Text>}
              </Pressable>
            </View>
          </View>
        </View>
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
  completedText: { color: c.income, fontSize: 11, fontWeight: "600" },
  progressTrack: { height: 6, backgroundColor: c.surface, borderRadius: 3, overflow: "hidden", marginBottom: 10 },
  progressFill: { height: 6, backgroundColor: c.savings, borderRadius: 3 },
  cardRow: { flexDirection: "row", justifyContent: "space-between" },
  goalStat: { fontSize: 13 },
  statLabel: { color: c.textMuted },
  statValue: { color: c.text, fontWeight: "600" },
  progressPct: { color: c.textMuted, fontSize: 12, marginTop: 6 },
  deadline: { color: c.exchange, fontSize: 12, marginTop: 4 },
  emptyText: { color: c.textMuted, textAlign: "center", marginTop: 32 },
  errorText: { color: c.expense },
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
  fabText: { color: "#fff", fontSize: 28, lineHeight: 32 },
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
  saveBtnText: { color: "#fff", fontWeight: "700" },
  btnDisabled: { opacity: 0.6 },
  formError: { color: c.expense, fontSize: 13, marginBottom: 12 },
});
