import { useState } from "react";
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import { useDateRangeReport } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";
import { caracasYearMonth } from "@/lib/date";
import type { DateRangeReportDay } from "@/lib/api/types";

const MONTH_NAMES = [
  "Ene", "Feb", "Mar", "Abr", "May", "Jun",
  "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
];

function fmt(n: number): string {
  return `$${n.toLocaleString("es-VE", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
}

function DayRow({ m }: { m: DateRangeReportDay }) {
  return (
    <View style={styles.monthRow}>
      <Text style={styles.monthName}>{m.date}</Text>
      <Text style={[styles.cell, { color: c.income }]}>{fmt(Number(m.income))}</Text>
      <Text style={[styles.cell, { color: c.expense }]}>{fmt(Number(m.expenses))}</Text>
      <Text style={[styles.cell, { color: m.savings >= 0 ? c.savings : c.expense }]}>
        {fmt(Number(m.savings))}
      </Text>
    </View>
  );
}

export default function ReportsScreen() {
  const currentYear = Number(caracasYearMonth().year);
  const [startDate, setStartDate] = useState(`${currentYear}-01-01`);
  const [endDate, setEndDate] = useState(`${currentYear}-12-31`);
  const [currency, setCurrency] = useState<"USD" | "VES" | "USDT">("USD");
  const range = useDateRangeReport(startDate, endDate, currency);
  const [hasQueried, setHasQueried] = useState(false);

  function queryRange() {
    setHasQueried(true);
    void range.refresh();
  }

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.content} refreshControl={<RefreshControl refreshing={range.loading} onRefresh={() => { if (hasQueried) void range.refresh(); }} tintColor={c.primaryLight} colors={[c.primaryLight]} />}>
        <Text style={styles.heading}>Informe</Text>

        <View style={styles.rangeCard}>
          <Text style={styles.sectionLabel}>Período personalizado (máximo un año)</Text>
          <View style={styles.inputRow}>
            <TextInput style={styles.input} value={startDate} onChangeText={setStartDate} placeholder="AAAA-MM-DD" placeholderTextColor={c.textDim} />
            <TextInput style={styles.input} value={endDate} onChangeText={setEndDate} placeholder="AAAA-MM-DD" placeholderTextColor={c.textDim} />
          </View>
          <View style={styles.inputRow}>
            {(["USD", "VES", "USDT"] as const).map((value) => (
              <Pressable key={value} style={[styles.currencyBtn, currency === value && styles.currencyBtnActive]} onPress={() => setCurrency(value)}>
                <Text style={styles.currencyText}>{value}</Text>
              </Pressable>
            ))}
            <Pressable style={styles.loadRangeBtn} onPress={queryRange}><Text style={styles.loadRangeText}>Consultar período</Text></Pressable>
          </View>
          {range.loading && <ActivityIndicator color={c.primaryLight} />}
          {range.error && <Text style={styles.errorText}>{range.error}</Text>}
          {/* Exportación PDF oculta hasta resolver la mejora registrada en IMPROVEMENTS.md. */}
        </View>

        {!hasQueried ? (
          <Text style={styles.emptyText}>Selecciona las fechas y consulta el período para ver el informe.</Text>
        ) : range.loading ? (
          <View style={styles.center}>
            <ActivityIndicator color={c.primaryLight} size="large" />
          </View>
        ) : range.error ? (
          <View style={styles.center}>
            <Text style={styles.errorText}>{range.error}</Text>
          </View>
        ) : range.report && !Array.isArray(range.report.days) ? (
          <Text style={styles.errorText}>No se recibió el detalle diario. Pulsa Consultar período para intentarlo nuevamente.</Text>
        ) : range.report ? (
          <>
            <View style={styles.tableHeader}>
              <Text style={styles.tableHeaderCell}>Fecha</Text>
              <Text style={[styles.tableHeaderCell, { color: c.income }]}>Ingresos</Text>
              <Text style={[styles.tableHeaderCell, { color: c.expense }]}>Gastos</Text>
              <Text style={[styles.tableHeaderCell, { color: c.savings }]}>Ahorros</Text>
            </View>
            {range.report.days.map((m) => <DayRow key={m.date} m={m} />)}
            <View style={styles.totalRow}>
              <Text style={styles.totalRowLabel}>Total</Text>
              <Text style={[styles.cell, { color: c.income }]}>{fmt(Number(range.report.total_income))}</Text>
              <Text style={[styles.cell, { color: c.expense }]}>{fmt(Number(range.report.total_expenses))}</Text>
              <Text style={[styles.cell, { color: c.savings }]}>{fmt(Number(range.report.total_savings))}</Text>
            </View>
          </>
        ) : null}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  content: { padding: 20, paddingBottom: 60 },
  heading: { fontSize: 22, fontWeight: "700", color: c.textWhite, marginBottom: 16 },
  center: { paddingVertical: 60, alignItems: "center", gap: 12 },
  rangeCard: { backgroundColor: c.bg2, borderRadius: 12, padding: 14, marginBottom: 18, gap: 10 },
  sectionLabel: { color: c.textWhite, fontWeight: "700", fontSize: 14 },
  inputRow: { flexDirection: "row", gap: 8, alignItems: "center" },
  input: { flex: 1, color: c.textWhite, backgroundColor: c.bg1, borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, borderWidth: 1, borderColor: c.border },
  currencyBtn: { paddingHorizontal: 10, paddingVertical: 7, borderRadius: 7, borderWidth: 1, borderColor: c.border },
  currencyBtnActive: { backgroundColor: c.primaryDim, borderColor: c.primary },
  currencyText: { color: c.textWhite, fontSize: 12, fontWeight: "600" },
  loadRangeText: { color: c.onPrimary, fontWeight: "600" },
  loadRangeBtn: { marginLeft: "auto", paddingHorizontal: 12, paddingVertical: 8, borderRadius: 8, backgroundColor: c.primary },
  pdfBtn: { alignSelf: "flex-start", backgroundColor: c.primaryDim, borderRadius: 8, paddingHorizontal: 12, paddingVertical: 8 },
  pdfText: { color: c.primaryLight, fontWeight: "600" },
  emptyText: { color: c.textMuted, textAlign: "center", marginTop: 30 },
  tableHeader: { flexDirection: "row", paddingVertical: 8, borderBottomWidth: 1, borderColor: c.borderMid, marginBottom: 4 },
  tableHeaderCell: { flex: 1, color: c.textDim, fontSize: 11, fontWeight: "600", textTransform: "uppercase", textAlign: "center" },
  monthRow: { flexDirection: "row", paddingVertical: 10, borderBottomWidth: 1, borderColor: c.border },
  monthName: { flex: 1, color: c.text, fontSize: 13, textAlign: "center" },
  cell: { flex: 1, fontSize: 13, textAlign: "center", fontVariant: ["tabular-nums"] },
  totalRow: { flexDirection: "row", paddingVertical: 12, borderTopWidth: 2, borderColor: c.primaryLight, marginTop: 4 },
  totalRowLabel: { flex: 1, color: c.textWhite, fontWeight: "700", textAlign: "center" },
  errorText,
  retryBtn: { marginTop: 8, paddingHorizontal: 20, paddingVertical: 8, backgroundColor: c.bg2, borderRadius: 8 },
  retryText: { color: c.text },
});
