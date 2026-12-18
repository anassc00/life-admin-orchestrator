import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Alert, Modal, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { useFocusEffect, useRouter } from "expo-router";

import { createBudgetPlan, deleteBudgetItem, deleteBudgetPlan, depositToSavings, getBudgetPlan, getBudgetPlans, getMarketRates, getSavingsGoals, moveBudgetItem, registerExpense, setBudgetItem, updateBudgetPlan } from "@/lib/api/client";
import { useAccounts, useCategories } from "@/features/finance/useFinance";
import { caracasDate, MONTH_NAMES } from "@/lib/date";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";
import type { AccountSummary, BudgetPlanDetail, BudgetPlanSummary, Category, MarketRate, SavingsGoal } from "@/lib/api/types";

const PERIODS = ["Mes completo", "Primera quincena", "Segunda quincena"];
const money = (value: number) => Number(value).toLocaleString("es-VE", { style: "currency", currency: "USD" });

function periodLabel(plan: BudgetPlanSummary | BudgetPlanDetail): string {
  const period = plan.period_type === "monthly" ? PERIODS[0] : PERIODS[plan.biweekly_period ?? 1];
  return `${period} · ${MONTH_NAMES[plan.month - 1]} ${plan.year}`;
}

function planStartDate(plan: BudgetPlanSummary): number {
  const day = plan.period_type === "biweekly" && plan.biweekly_period === 2 ? 16 : 1;
  return Date.UTC(plan.year, plan.month - 1, day);
}

function sortPlansByClosestDate(plansToSort: BudgetPlanSummary[]): BudgetPlanSummary[] {
  const today = Date.parse(`${caracasDate()}T00:00:00Z`);
  return [...plansToSort].sort((first, second) => {
    const distance = Math.abs(planStartDate(first) - today) - Math.abs(planStartDate(second) - today);
    return distance || planStartDate(second) - planStartDate(first);
  });
}

function isBudgetFinished(plan: BudgetPlanDetail): boolean {
  const lastDay = new Date(Date.UTC(plan.year, plan.month, 0)).getUTCDate();
  const endDay = plan.period_type === "monthly" || plan.biweekly_period === 2 ? lastDay : 15;
  const endDate = `${plan.year}-${String(plan.month).padStart(2, "0")}-${String(endDay).padStart(2, "0")}`;
  return caracasDate() > endDate;
}

function categoryName(categoryId: string | null, categories: Category[]): string {
  if (!categoryId) return "Ahorros";
  const category = categories.find((item) => item.category_id === categoryId);
  if (!category) return "Categoría";
  const parent = category.parent_category_id ? categories.find((item) => item.category_id === category.parent_category_id) : null;
  return parent ? `${parent.name} · ${category.name}` : category.name;
}

function budgetItemGroup(item: BudgetPlanDetail["items"][number], categories: Category[], savingsGoals: SavingsGoal[]) {
  if (item.savings_goal_id) {
    return { key: "savings", title: "Ahorros", label: savingsGoals.find((goal) => goal.goal_id === item.savings_goal_id)?.motive ?? "Meta" };
  }
  const category = categories.find((entry) => entry.category_id === item.category_id);
  if (!category) return { key: "unknown", title: "Categorías", label: item.notes ?? "Categoría" };
  const parent = category.parent_category_id ? categories.find((entry) => entry.category_id === category.parent_category_id) : null;
  return {
    key: parent?.category_id ?? category.category_id,
    title: parent?.name ?? category.name,
    label: parent ? `${category.name}${item.notes ? ` · ${item.notes}` : ""}` : (item.notes ?? category.name),
  };
}

function accountCurrency(account: AccountSummary | undefined): "VES" | "USD" | "USDT" | undefined {
  return account?.supported_currencies?.[0] as "VES" | "USD" | "USDT" | undefined;
}

function accountBalance(account: AccountSummary): number {
  const currency = accountCurrency(account);
  return Number(currency ? account.current_balance?.[currency] ?? 0 : 0);
}

export default function PlanningScreen() {
  const router = useRouter();
  const { accounts } = useAccounts();
  const { categories } = useCategories();
  const [plans, setPlans] = useState<BudgetPlanSummary[]>([]);
  const [detail, setDetail] = useState<BudgetPlanDetail | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [editBudgetOpen, setEditBudgetOpen] = useState(false);
  const [editBudgetAmount, setEditBudgetAmount] = useState("");
  const [plannedOpen, setPlannedOpen] = useState(false);
  const [payItem, setPayItem] = useState<BudgetPlanDetail["items"][number] | null>(null);
  const [payAccountId, setPayAccountId] = useState("");
  const [payUsd, setPayUsd] = useState("");
  const [payAmount, setPayAmount] = useState("");
  const [rates, setRates] = useState<MarketRate[]>([]);
  const [createYear, setCreateYear] = useState(String(new Date().getFullYear()));
  const [createMonth, setCreateMonth] = useState(new Date().getMonth() + 1);
  const [createPeriod, setCreatePeriod] = useState(0);
  const [createAmount, setCreateAmount] = useState("");
  const [plannedCategoryId, setPlannedCategoryId] = useState("");
  const [plannedParentCategoryId, setPlannedParentCategoryId] = useState("");
  const [plannedAmount, setPlannedAmount] = useState("");
  const [plannedNotes, setPlannedNotes] = useState("");
  const [plannedKind, setPlannedKind] = useState<"expense" | "savings">("expense");
  const [plannedGoalId, setPlannedGoalId] = useState("");
  const [savingsGoals, setSavingsGoals] = useState<SavingsGoal[]>([]);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingAmount, setEditingAmount] = useState("");
  const [editingNotes, setEditingNotes] = useState("");
  const [movingItem, setMovingItem] = useState<BudgetPlanDetail["items"][number] | null>(null);
  const [destinationPlanId, setDestinationPlanId] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const parentCategories = categories.filter((category) => !category.parent_category_id);
  const plannedSubcategories = categories.filter((category) => category.parent_category_id === plannedParentCategoryId);
  const budgetFinished = detail ? isBudgetFinished(detail) : false;
  const groupedItems = detail ? detail.items.reduce<Array<{ key: string; title: string; items: BudgetPlanDetail["items"]; nested: boolean }>>((groups, item) => {
    const group = budgetItemGroup(item, categories, savingsGoals);
    const category = categories.find((entry) => entry.category_id === item.category_id);
    const nested = Boolean(item.savings_goal_id || item.notes || category?.parent_category_id);
    const existing = groups.find((entry) => entry.key === group.key);
    if (existing) { existing.items.push(item); existing.nested = existing.nested || nested; }
    else groups.push({ key: group.key, title: group.title, items: [item], nested });
    return groups;
  }, []) : [];

  const refreshPlans = useCallback(async () => {
    setLoading(true); setError(null);
    try { setPlans(sortPlansByClosestDate(await getBudgetPlans())); }
    catch (err) { setError(err instanceof Error ? err.message : "No se pudieron cargar los presupuestos."); }
    finally { setLoading(false); }
  }, []);
  useFocusEffect(useCallback(() => {
    void refreshPlans();
    if (detail) {
      void getBudgetPlan(
        detail.year,
        detail.month,
        detail.period_type,
        detail.biweekly_period as 1 | 2 | undefined,
      ).then(setDetail).catch(() => undefined);
    }
  }, [refreshPlans, detail?.year, detail?.month, detail?.period_type, detail?.biweekly_period]));
  useEffect(() => { void getSavingsGoals().then(setSavingsGoals).catch(() => setSavingsGoals([])); }, []);

  async function openDetail(plan: BudgetPlanSummary | BudgetPlanDetail) {
    setLoading(true); setError(null);
    try { setDetail(await getBudgetPlan(plan.year, plan.month, plan.period_type, plan.biweekly_period as 1 | 2 | undefined)); }
    catch (err) { setError(err instanceof Error ? err.message : "No se pudo cargar el detalle."); }
    finally { setLoading(false); }
  }

  const refreshCurrentBudget = useCallback(async () => {
    await refreshPlans();
    if (!detail) return;
    try {
      setDetail(await getBudgetPlan(detail.year, detail.month, detail.period_type, detail.biweekly_period as 1 | 2 | undefined));
    } catch {
      // The existing detail remains visible if a pull-to-refresh request fails.
    }
  }, [refreshPlans, detail?.year, detail?.month, detail?.period_type, detail?.biweekly_period]);

  async function create() {
    const amount = Number(createAmount.replace(",", "."));
    if (!Number.isFinite(amount) || amount <= 0) { setError("Introduce un monto mayor que cero."); return; }
    setSaving(true); setError(null);
    try {
      await createBudgetPlan({ year: Number(createYear), month: createMonth, budget_usd: amount, period_type: createPeriod === 0 ? "monthly" : "biweekly", biweekly_period: createPeriod === 0 ? undefined : createPeriod as 1 | 2 });
      setCreateAmount(""); setCreateOpen(false); await refreshPlans();
    } catch (err) { setError(err instanceof Error ? err.message : "No se pudo crear el presupuesto."); }
    finally { setSaving(false); }
  }

  async function saveBudgetAmount() {
    const amount = Number(editBudgetAmount.replace(",", "."));
    if (!detail || !Number.isFinite(amount) || amount <= 0) { setError("Introduce un monto mayor que cero."); return; }
    setSaving(true); setError(null);
    try { await updateBudgetPlan(detail.plan_id, amount); setEditBudgetOpen(false); await openDetail(detail); await refreshPlans(); }
    catch (err) { setError(err instanceof Error ? err.message : "No se pudo editar el presupuesto."); }
    finally { setSaving(false); }
  }

  async function removePlannedItem(item: BudgetPlanDetail["items"][number]) {
    if (!detail || Number(item.actual_usd) > 0) return;
    Alert.alert("Eliminar partida", "¿Quieres eliminar esta partida del presupuesto?", [
      { text: "Cancelar", style: "cancel" },
      { text: "Eliminar", style: "destructive", onPress: async () => {
        setSaving(true); setError(null);
        try { await deleteBudgetItem(detail.plan_id, item.item_id); await openDetail(detail); }
        catch (err) { setError(err instanceof Error ? err.message : "No se pudo eliminar la partida."); }
        finally { setSaving(false); }
      } },
    ]);
  }

  function confirmDeletePlan(plan: BudgetPlanSummary) {
    Alert.alert("Eliminar presupuesto", `¿Quieres eliminar ${periodLabel(plan)}?`, [
      { text: "Cancelar", style: "cancel" },
      { text: "Eliminar", style: "destructive", onPress: async () => {
        setSaving(true); setError(null);
        try { await deleteBudgetPlan(plan.plan_id); await refreshPlans(); }
        catch (err) { setError(err instanceof Error ? err.message : "No se pudo eliminar el presupuesto."); }
        finally { setSaving(false); }
      } },
    ]);
  }

  async function saveItem(item: BudgetPlanDetail["items"][number]) {
    const amount = Number(editingAmount.replace(",", "."));
    if (!detail || (!item.category_id && !item.savings_goal_id) || !Number.isFinite(amount) || amount < 0) return;
    setSaving(true); setError(null);
    try { await setBudgetItem(detail.plan_id, item.category_id, amount, editingNotes, item.savings_goal_id); setEditingId(null); await openDetail(detail); }
    catch (err) { setError(err instanceof Error ? err.message : "No se pudo editar el monto."); }
    finally { setSaving(false); }
  }

  async function addPlannedItem() {
    const amount = Number(plannedAmount.replace(",", "."));
    if (!detail || (plannedKind === "expense" ? !plannedCategoryId : !plannedGoalId) || !Number.isFinite(amount) || amount < 0) {
      setError(plannedKind === "expense" ? "Selecciona una categoría e introduce un monto válido." : "Selecciona una meta e introduce un monto válido.");
      return;
    }
    setSaving(true); setError(null);
    try {
      await setBudgetItem(detail.plan_id, plannedKind === "expense" ? plannedCategoryId : null, amount, plannedNotes, plannedKind === "savings" ? plannedGoalId : null);
      setPlannedCategoryId(""); setPlannedGoalId(""); setPlannedAmount(""); setPlannedNotes("");
      setPlannedParentCategoryId(""); setPlannedOpen(false);
      await openDetail(detail);
    } catch (err) { setError(err instanceof Error ? err.message : "No se pudo agregar la partida."); }
    finally { setSaving(false); }
  }

  async function moveItem() {
    if (!detail || !movingItem) return;
    if (!destinationPlanId) {
      setError("Selecciona un presupuesto destino.");
      return;
    }
    setSaving(true); setError(null);
    try {
      await moveBudgetItem(detail.plan_id, movingItem.item_id, destinationPlanId);
      setMovingItem(null); setDestinationPlanId(""); await openDetail(detail);
    } catch (err) { setError(err instanceof Error ? err.message : "No se pudo mover la partida."); }
    finally { setSaving(false); }
  }

  function openCategoryCreator(parentId?: string) {
    router.push({ pathname: "/(app)/new-category", params: parentId ? { parentId } : {} });
  }

  function openPayModal(item: BudgetPlanDetail["items"][number]) {
    setPayItem(item); setPayUsd(String(item.planned_usd)); setPayAmount("");
    setPayAccountId(accounts.find((account) => accountBalance(account) > 0)?.account_id ?? "");
    void getMarketRates().then(setRates).catch(() => setRates([]));
  }

  const selectedAccount = accounts.find((account) => account.account_id === payAccountId);
  const selectedCurrency = accountCurrency(selectedAccount);
  const bcvRate = rates.find((rate) => rate.source.toLowerCase() === "bcv" && rate.currency_pair === "USD/VES" && rate.rate);

  useEffect(() => {
    const usd = Number(payUsd.replace(",", "."));
    if (!selectedCurrency || !Number.isFinite(usd)) { setPayAmount(""); return; }
    setPayAmount(selectedCurrency === "VES" ? (bcvRate?.rate ? (usd * bcvRate.rate).toFixed(2) : "") : usd.toFixed(2));
  }, [selectedCurrency, payUsd, bcvRate?.rate]);

  async function confirmPayment() {
    if (!detail || !payItem || !selectedAccount || !selectedCurrency) return;
    const amount = Number(payAmount.replace(",", "."));
    if (!Number.isFinite(amount) || amount <= 0) { setError("Confirma un monto válido para el pago."); return; }
    const selectedCategory = categories.find((category) => category.category_id === payItem.category_id);
    setSaving(true); setError(null);
    try {
      if (payItem.savings_goal_id) {
        await depositToSavings({ goal_id: payItem.savings_goal_id, account_id: selectedAccount.account_id, amount, currency: selectedCurrency, date: caracasDate(), notes: payItem.notes ?? `Aporte presupuestado: ${savingsGoals.find((goal) => goal.goal_id === payItem.savings_goal_id)?.motive ?? "Meta de ahorro"}`, budget_plan_id: detail.plan_id, planned_item_id: payItem.item_id });
      } else {
        await registerExpense({ account_id: selectedAccount.account_id, category_id: payItem.category_id ?? undefined, category_name: selectedCategory?.name ?? "Gasto presupuestado", amount, currency: selectedCurrency, date: caracasDate(), description: `Pago presupuestado: ${categoryName(payItem.category_id, categories)}`, notes: payItem.notes ?? undefined, budget_plan_id: detail.plan_id, planned_item_id: payItem.item_id });
      }
      setPayItem(null); await openDetail(detail);
    } catch (err) { setError(err instanceof Error ? err.message : "No se pudo registrar el pago."); }
    finally { setSaving(false); }
  }

  return <View style={styles.container}>
    {detail ? <ScrollView contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={loading} onRefresh={() => void refreshCurrentBudget()} tintColor={c.primaryLight} colors={[c.primaryLight]} />}>
      <Pressable style={styles.back} onPress={() => { setDetail(null); void refreshPlans(); }}><Ionicons name="arrow-back" size={20} color={c.primaryLight} /><Text style={styles.link}>Todos los presupuestos</Text></Pressable>
      <Text style={styles.heading}>{periodLabel(detail)}</Text>
      <View style={styles.summary}><View style={styles.summaryLine}><Text style={styles.text}>Disponible: {money(Number(detail.budget_usd))}</Text>{!budgetFinished && <Pressable onPress={() => { setEditBudgetAmount(String(detail.budget_usd)); setEditBudgetOpen(true); }} accessibilityLabel="Editar monto total del presupuesto"><Ionicons name="pencil" size={18} color={c.primaryLight} /></Pressable>}</View><Text style={styles.text}>Planificado: {money(Number(detail.total_planned_usd))}</Text><Text style={styles.text}>Gastado: {money(Number(detail.total_actual_usd))}</Text><Text style={styles.remaining}>Sobrante: {money(Number(detail.budget_residual_usd))}</Text></View>
      <Text style={styles.label}>Detalle por categoría</Text>
      {detail.items.length === 0 && <Text style={styles.helper}>Todavía no hay partidas en este presupuesto.</Text>}
      {groupedItems.map((group) => <View key={group.key} style={group.nested ? styles.nestedGroup : undefined}>
        {group.nested ? <Text style={styles.groupTitle}>{group.title}</Text> : null}
        <View style={group.nested ? styles.nestedItems : undefined}>
        {group.items.map((item) => <View key={item.item_id} style={styles.item}>
        <View style={styles.itemHeader}><Text style={styles.text}>{budgetItemGroup(item, categories, savingsGoals).label}</Text><View style={styles.itemActions}>
          {(item.category_id || item.savings_goal_id) && <Pressable disabled={budgetFinished || Number(item.actual_usd) > 0} onPress={() => { setEditingId(item.item_id); setEditingAmount(String(item.planned_usd)); setEditingNotes(item.notes ?? ""); }} accessibilityLabel="Editar monto"><Ionicons name="pencil" size={19} color={budgetFinished || Number(item.actual_usd) > 0 ? c.textMuted : c.primaryLight} /></Pressable>}
          {(item.category_id || item.savings_goal_id) && <Pressable disabled={Number(item.actual_usd) > 0} onPress={() => openPayModal(item)} accessibilityLabel={item.savings_goal_id ? "Registrar aporte a la meta" : "Marcar como pagado"}><Ionicons name="checkmark-circle-outline" size={22} color={Number(item.actual_usd) > 0 ? c.textMuted : c.income} /></Pressable>}
          {(item.category_id || item.savings_goal_id) && <Pressable disabled={Number(item.actual_usd) > 0} onPress={() => { setMovingItem(item); setDestinationPlanId(""); setError(null); }} accessibilityLabel="Mover a otro presupuesto"><Ionicons name="swap-horizontal-outline" size={21} color={Number(item.actual_usd) > 0 ? c.textMuted : c.exchange} /></Pressable>}
          {(item.category_id || item.savings_goal_id) && <Pressable disabled={Number(item.actual_usd) > 0 || saving} onPress={() => void removePlannedItem(item)} accessibilityLabel="Eliminar gasto planificado"><Ionicons name="trash-outline" size={19} color={Number(item.actual_usd) > 0 ? c.textMuted : c.danger} /></Pressable>}
        </View></View>
        {editingId === item.item_id && <View style={styles.editRow}><TextInput style={styles.smallInput} keyboardType="decimal-pad" value={editingAmount} onChangeText={setEditingAmount} /><TextInput style={styles.smallInput} placeholder="Nota (opcional)" placeholderTextColor={c.textMuted} value={editingNotes} onChangeText={setEditingNotes} /><Pressable style={styles.smallButton} onPress={() => void saveItem(item)}><Text style={styles.buttonText}>Guardar</Text></Pressable></View>}
        <Text style={styles.helper}>Previsto: {money(Number(item.planned_usd))} · Gastado: {money(Number(item.actual_usd))}</Text>
        {item.notes ? <Text style={styles.note}>Nota: {item.notes}</Text> : null}
        </View>)}
        </View>
      </View>)}
      <View style={styles.sectionHeader}><Text style={styles.label}>Agregar gasto planificado</Text><Pressable style={styles.addButton} onPress={() => { setError(null); setPlannedOpen(true); }} accessibilityLabel="Agregar gasto planificado"><Ionicons name="add" size={20} color={c.primaryLight} /></Pressable></View>
    </ScrollView> : <ScrollView contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={loading} onRefresh={() => void refreshCurrentBudget()} tintColor={c.primaryLight} colors={[c.primaryLight]} />}>
      <Text style={styles.heading}>Presupuestos</Text>
      <Text style={styles.helper}>Selecciona un período para consultar y administrar sus partidas.</Text>
      {error ? <Text style={styles.error}>{error}</Text> : null}
      {loading ? <ActivityIndicator color={c.primaryLight} /> : plans.length === 0 ? <Text style={styles.empty}>Todavía no hay presupuestos.</Text> : plans.map((plan) => <Pressable key={plan.plan_id} style={styles.card} onPress={() => void openDetail(plan)} onLongPress={() => confirmDeletePlan(plan)} delayLongPress={500}><View style={styles.titleRow}><Text style={styles.text}>{periodLabel(plan)}</Text><Ionicons name="chevron-forward" size={20} color={c.textMuted} /></View></Pressable>)}
    </ScrollView>}

    <Modal visible={createOpen} transparent animationType="slide" onRequestClose={() => setCreateOpen(false)}><View style={styles.modalBackdrop}><View style={styles.modal}><Text style={styles.heading}>Crear presupuesto</Text><Text style={styles.label}>Año</Text><TextInput style={styles.input} value={createYear} onChangeText={setCreateYear} keyboardType="number-pad" /><Text style={styles.label}>Mes</Text><ScrollView horizontal>{MONTH_NAMES.map((name, index) => <Pressable key={name} style={[styles.chip, createMonth === index + 1 && styles.selected]} onPress={() => setCreateMonth(index + 1)}><Text style={styles.text}>{name}</Text></Pressable>)}</ScrollView><Text style={styles.label}>Período</Text><View style={styles.wrap}>{PERIODS.map((name, index) => <Pressable key={name} style={[styles.chip, createPeriod === index && styles.selected]} onPress={() => setCreatePeriod(index)}><Text style={styles.text}>{name}</Text></Pressable>)}</View><Text style={styles.label}>Monto disponible en USD</Text><TextInput style={styles.input} value={createAmount} onChangeText={setCreateAmount} keyboardType="decimal-pad" placeholder="0.00" placeholderTextColor={c.textMuted} /><Pressable style={styles.button} onPress={() => void create()} disabled={saving}><Text style={styles.buttonText}>{saving ? "Creando…" : "Crear"}</Text></Pressable><Pressable style={styles.cancel} onPress={() => setCreateOpen(false)}><Text style={styles.link}>Cancelar</Text></Pressable></View></View></Modal>

    <Modal visible={editBudgetOpen} transparent animationType="slide" onRequestClose={() => setEditBudgetOpen(false)}><View style={styles.modalBackdrop}><View style={styles.modal}><Text style={styles.heading}>Editar presupuesto</Text><Text style={styles.label}>Monto total disponible en USD</Text><TextInput style={styles.input} value={editBudgetAmount} onChangeText={setEditBudgetAmount} keyboardType="decimal-pad" placeholder="0.00" placeholderTextColor={c.textMuted} /><Pressable style={styles.button} onPress={() => void saveBudgetAmount()} disabled={saving}><Text style={styles.buttonText}>{saving ? "Guardando…" : "Guardar"}</Text></Pressable><Pressable style={styles.cancel} onPress={() => setEditBudgetOpen(false)}><Text style={styles.link}>Cancelar</Text></Pressable></View></View></Modal>

    <Modal visible={plannedOpen} transparent animationType="slide" onRequestClose={() => setPlannedOpen(false)}><View style={styles.modalBackdrop}><View style={styles.modal}><ScrollView keyboardShouldPersistTaps="handled"><Text style={styles.heading}>Agregar partida planificada</Text>{error ? <Text style={styles.error}>{error}</Text> : null}<Text style={styles.label}>Tipo de partida</Text><View style={styles.wrap}><Pressable style={[styles.chip, plannedKind === "expense" && styles.selected]} onPress={() => { setPlannedKind("expense"); setPlannedGoalId(""); }}><Text style={styles.text}>Gasto</Text></Pressable><Pressable style={[styles.chip, plannedKind === "savings" && styles.selected]} onPress={() => { setPlannedKind("savings"); setPlannedCategoryId(""); setPlannedParentCategoryId(""); }}><Text style={styles.text}>Ahorro</Text></Pressable></View>{plannedKind === "savings" ? <><Text style={styles.label}>Meta de ahorro</Text><ScrollView horizontal showsHorizontalScrollIndicator={false}>{savingsGoals.filter((goal) => !goal.is_completed).map((goal) => <Pressable key={goal.goal_id} disabled={saving} style={[styles.chip, plannedGoalId === goal.goal_id && styles.selected]} onPress={() => setPlannedGoalId(goal.goal_id)}><Text style={styles.text}>{goal.motive}</Text></Pressable>)}</ScrollView>{savingsGoals.filter((goal) => !goal.is_completed).length === 0 && <Text style={styles.helper}>No hay metas de ahorro activas.</Text>}</> : <><View style={styles.sectionHeader}><Text style={styles.label}>Categoría</Text><Pressable style={styles.addButton} onPress={() => openCategoryCreator()} accessibilityLabel="Crear categoría principal"><Ionicons name="add" size={20} color={c.primaryLight} /></Pressable></View><ScrollView horizontal showsHorizontalScrollIndicator={false}>{parentCategories.map((category) => <Pressable key={category.category_id} disabled={saving} style={[styles.chip, plannedParentCategoryId === category.category_id && styles.selected]} onPress={() => { setPlannedParentCategoryId(category.category_id); setPlannedCategoryId(category.category_id); }}><Text style={styles.text}>{category.name}</Text></Pressable>)}</ScrollView>{plannedParentCategoryId ? <><View style={styles.sectionHeader}><Text style={styles.label}>Subcategoría (opcional)</Text><Pressable style={styles.addButton} onPress={() => openCategoryCreator(plannedParentCategoryId)} accessibilityLabel="Crear subcategoría"><Ionicons name="add" size={20} color={c.primaryLight} /></Pressable></View>{plannedSubcategories.length > 0 ? <ScrollView horizontal showsHorizontalScrollIndicator={false}>{plannedSubcategories.map((category) => <Pressable key={category.category_id} disabled={saving} style={[styles.chip, plannedCategoryId === category.category_id && styles.selected]} onPress={() => setPlannedCategoryId(category.category_id)}><Text style={styles.text}>{category.name}</Text></Pressable>)}</ScrollView> : <Text style={styles.helper}>Todavía no hay subcategorías.</Text>}</> : <Text style={styles.helper}>Selecciona una categoría principal para continuar.</Text>}</>}<Text style={styles.label}>Monto planificado en USD</Text><TextInput style={styles.input} accessibilityLabel="Monto planificado en USD" placeholder="0.00" placeholderTextColor={c.textMuted} keyboardType="decimal-pad" value={plannedAmount} onChangeText={setPlannedAmount} editable={!saving} /><Text style={styles.label}>Nota (opcional)</Text><TextInput style={styles.input} accessibilityLabel="Nota del gasto planificado" placeholder="Agrega una nota" placeholderTextColor={c.textMuted} value={plannedNotes} onChangeText={setPlannedNotes} editable={!saving} /><Pressable disabled={saving} style={styles.button} onPress={() => void addPlannedItem()}><Text style={styles.buttonText}>{saving ? "Guardando…" : "Agregar al presupuesto"}</Text></Pressable><Pressable style={styles.cancel} onPress={() => setPlannedOpen(false)}><Text style={styles.link}>Cancelar</Text></Pressable></ScrollView></View></View></Modal>

    <Modal visible={Boolean(payItem)} transparent animationType="slide" onRequestClose={() => setPayItem(null)}><View style={styles.modalBackdrop}><View style={styles.modal}><Text style={styles.heading}>Confirmar pago</Text><Text style={styles.helper}>{payItem ? categoryName(payItem.category_id, categories) : ""}</Text><Text style={styles.label}>Monto presupuestado en USD</Text><TextInput style={styles.input} value={payUsd} onChangeText={setPayUsd} keyboardType="decimal-pad" /><Text style={styles.label}>Cuenta de pago</Text><ScrollView horizontal>{accounts.filter((account) => accountBalance(account) > 0).map((account) => <Pressable key={account.account_id} style={[styles.chip, payAccountId === account.account_id && styles.selected]} onPress={() => setPayAccountId(account.account_id)}><Text style={styles.text}>{account.name} ({accountCurrency(account)})</Text></Pressable>)}</ScrollView><Text style={styles.label}>Monto que se pagará en {selectedCurrency ?? "la cuenta"}</Text><TextInput style={styles.input} value={payAmount} onChangeText={setPayAmount} keyboardType="decimal-pad" placeholder="0.00" placeholderTextColor={c.textMuted} />{selectedCurrency === "VES" && bcvRate?.rate ? <Text style={styles.helper}>Tasa BCV usada: {bcvRate.rate}</Text> : null}<Pressable style={styles.button} onPress={() => void confirmPayment()} disabled={saving}><Text style={styles.buttonText}>{saving ? "Guardando…" : "Confirmar pago"}</Text></Pressable><Pressable style={styles.cancel} onPress={() => setPayItem(null)}><Text style={styles.link}>Cancelar</Text></Pressable></View></View></Modal>
    <Modal visible={Boolean(movingItem)} transparent animationType="slide" onRequestClose={() => setMovingItem(null)}><View style={styles.modalBackdrop}><View style={styles.modal}><Text style={styles.heading}>Mover gasto planificado</Text>{error ? <Text style={styles.error}>{error}</Text> : null}<Text style={styles.helper}>{movingItem ? categoryName(movingItem.category_id, categories) : ""} · {movingItem ? money(Number(movingItem.planned_usd)) : ""}</Text><Text style={styles.label}>Presupuesto destino</Text><ScrollView>{plans.filter((plan) => plan.plan_id !== detail?.plan_id).map((plan) => <Pressable key={plan.plan_id} style={[styles.chip, destinationPlanId === plan.plan_id && styles.selected]} onPress={() => { setDestinationPlanId(plan.plan_id); setError(null); }}><Text style={styles.text}>{periodLabel(plan)}</Text></Pressable>)}{plans.filter((plan) => plan.plan_id !== detail?.plan_id).length === 0 && <Text style={styles.helper}>No hay otro presupuesto disponible.</Text>}</ScrollView><Pressable style={styles.button} onPress={() => void moveItem()} disabled={saving}><Text style={styles.buttonText}>{saving ? "Moviendo…" : "Confirmar movimiento"}</Text></Pressable><Pressable style={styles.cancel} onPress={() => setMovingItem(null)}><Text style={styles.link}>Cancelar</Text></Pressable></View></View></Modal>
    {detail ? null : <Pressable style={styles.fab} onPress={() => setCreateOpen(true)} accessibilityLabel="Crear presupuesto"><Text style={styles.fabText}>+</Text></Pressable>}
  </View>;
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 }, content: { padding: 20, paddingBottom: 110 }, heading: { color: c.textWhite, fontSize: 23, fontWeight: "700", marginBottom: 12 }, titleRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" }, back: { flexDirection: "row", alignItems: "center", gap: 8, marginBottom: 18 }, text: { color: c.text, marginVertical: 3 }, helper: { color: c.textMuted, marginVertical: 8 }, note: { color: c.textSoft, fontSize: 12, marginTop: 4 }, label: { color: c.text, fontWeight: "600", marginVertical: 10 }, groupTitle: { color: c.textWhite, fontWeight: "700", fontSize: 16, marginTop: 12, marginBottom: 8 }, nestedGroup: { marginTop: 8 }, nestedItems: { backgroundColor: c.bg2, borderRadius: 10, paddingHorizontal: 12 }, remaining: { color: c.primaryLight, fontWeight: "700", marginTop: 4 }, error: { ...errorText, marginVertical: 10 }, empty: { color: c.textMuted, textAlign: "center", marginTop: 40 }, summary: { backgroundColor: c.bg2, borderRadius: 12, padding: 14, marginBottom: 12 }, summaryLine: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" }, card: { backgroundColor: c.bg2, borderColor: c.border, borderWidth: 1, borderRadius: 12, padding: 16, marginVertical: 8 }, item: { paddingVertical: 14, borderBottomWidth: 1, borderColor: c.border }, itemHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" }, itemActions: { flexDirection: "row", gap: 18 }, editRow: { flexDirection: "row", alignItems: "center", gap: 8, marginTop: 6 }, sectionHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" }, addButton: { width: 32, height: 32, borderRadius: 16, borderWidth: 1, borderColor: c.primaryLight, justifyContent: "center", alignItems: "center" }, input: { color: c.text, backgroundColor: c.bg2, borderColor: c.border, borderWidth: 1, borderRadius: 8, padding: 12 }, smallInput: { flex: 1, color: c.text, backgroundColor: c.bg2, borderColor: c.border, borderWidth: 1, borderRadius: 8, padding: 9 }, wrap: { flexDirection: "row", flexWrap: "wrap" }, chip: { backgroundColor: c.bg2, borderColor: c.border, borderWidth: 1, borderRadius: 16, padding: 10, marginRight: 8, marginBottom: 8 }, selected: { borderColor: c.primaryLight, backgroundColor: c.primaryDim }, button: { backgroundColor: c.primary, padding: 14, borderRadius: 8, alignItems: "center", marginTop: 14 }, smallButton: { backgroundColor: c.primary, paddingHorizontal: 12, paddingVertical: 9, borderRadius: 8 }, buttonText: { color: c.onPrimary, fontWeight: "700" }, cancel: { alignItems: "center", padding: 14 }, link: { color: c.primaryLight, paddingVertical: 6 }, modalBackdrop: { flex: 1, backgroundColor: "rgba(0,0,0,0.65)", justifyContent: "flex-end" }, modal: { backgroundColor: c.bg1, borderTopLeftRadius: 18, borderTopRightRadius: 18, padding: 20, maxHeight: "90%" }, fab: { position: "absolute", right: 24, bottom: 28, width: 56, height: 56, borderRadius: 28, backgroundColor: c.primary, justifyContent: "center", alignItems: "center", elevation: 8 }, fabText: { color: c.onPrimary, fontSize: 28, lineHeight: 32 },
});
