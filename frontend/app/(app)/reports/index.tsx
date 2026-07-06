import { useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { useAnnualReport } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import type { AnnualReportMonth } from "@/lib/api/types";

const MONTH_NAMES = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

function fmt(n: number): string {
  return `$${n.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
}

function MonthRow({ m }: { m: AnnualReportMonth }) {
  return (
    <View style={styles.monthRow}>
      <Text style={styles.monthName}>{MONTH_NAMES[m.month - 1]}</Text>
      <Text style={[styles.cell, { color: c.income }]}>{fmt(Number(m.income_usd))}</Text>
      <Text style={[styles.cell, { color: c.expense }]}>{fmt(Number(m.expenses_usd))}</Text>
      <Text style={[styles.cell, { color: m.savings_usd >= 0 ? c.savings : c.expense }]}>
        {fmt(Number(m.savings_usd))}
      </Text>
    </View>
  );
}

export default function ReportsScreen() {
  const currentYear = new Date().getFullYear();
  const [year, setYear] = useState(currentYear);
  const { report, loading, error, refresh } = useAnnualReport(year);

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.heading}>Annual Report</Text>

        {/* Year selector */}
        <View style={styles.yearRow}>
          <Pressable style={styles.yearBtn} onPress={() => setYear(year - 1)}>
            <Text style={styles.yearBtnText}>‹</Text>
          </Pressable>
          <Text style={styles.yearLabel}>{year}</Text>
          <Pressable
            style={[styles.yearBtn, year >= currentYear && styles.yearBtnDisabled]}
            onPress={() => year < currentYear && setYear(year + 1)}
            disabled={year >= currentYear}
          >
            <Text style={[styles.yearBtnText, year >= currentYear && { color: c.textDim }]}>›</Text>
          </Pressable>
        </View>

        {loading ? (
          <View style={styles.center}>
            <ActivityIndicator color={c.primaryLight} size="large" />
          </View>
        ) : error ? (
          <View style={styles.center}>
            <Text style={styles.errorText}>{error}</Text>
            <Pressable style={styles.retryBtn} onPress={refresh}>
              <Text style={styles.retryText}>Retry</Text>
            </Pressable>
          </View>
        ) : report ? (
          <>
            {/* Totals */}
            <View style={styles.totalsRow}>
              <View style={styles.totalCard}>
                <Text style={styles.totalLabel}>Income</Text>
                <Text style={[styles.totalValue, { color: c.income }]}>{fmt(Number(report.total_income_usd))}</Text>
              </View>
              <View style={styles.totalCard}>
                <Text style={styles.totalLabel}>Expenses</Text>
                <Text style={[styles.totalValue, { color: c.expense }]}>{fmt(Number(report.total_expenses_usd))}</Text>
              </View>
              <View style={styles.totalCard}>
                <Text style={styles.totalLabel}>Savings</Text>
                <Text style={[styles.totalValue, { color: c.savings }]}>{fmt(Number(report.total_savings_usd))}</Text>
              </View>
            </View>

            {/* Peak months */}
            {(report.peak_expense_month || report.peak_savings_month) && (
              <View style={styles.peakRow}>
                {report.peak_expense_month && (
                  <Text style={styles.peakLabel}>
                    Peak expenses: <Text style={{ color: c.expense }}>{MONTH_NAMES[report.peak_expense_month - 1]}</Text>
                  </Text>
                )}
                {report.peak_savings_month && (
                  <Text style={styles.peakLabel}>
                    Best savings: <Text style={{ color: c.savings }}>{MONTH_NAMES[report.peak_savings_month - 1]}</Text>
                  </Text>
                )}
              </View>
            )}

            {/* Monthly breakdown table */}
            <View style={styles.tableHeader}>
              <Text style={styles.tableHeaderCell}>Month</Text>
              <Text style={[styles.tableHeaderCell, { color: c.income }]}>Income</Text>
              <Text style={[styles.tableHeaderCell, { color: c.expense }]}>Expenses</Text>
              <Text style={[styles.tableHeaderCell, { color: c.savings }]}>Savings</Text>
            </View>
            {report.months.map((m) => <MonthRow key={m.month} m={m} />)}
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
  yearRow: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 20, marginBottom: 20 },
  yearBtn: { padding: 10 },
  yearBtnText: { color: c.primaryLight, fontSize: 24, fontWeight: "300" },
  yearBtnDisabled: { opacity: 0.3 },
  yearLabel: { color: c.textWhite, fontSize: 20, fontWeight: "700", minWidth: 60, textAlign: "center" },
  totalsRow: { flexDirection: "row", gap: 8, marginBottom: 16 },
  totalCard: { flex: 1, backgroundColor: c.bg2, borderRadius: 12, padding: 12, alignItems: "center" },
  totalLabel: { color: c.textMuted, fontSize: 11, marginBottom: 4 },
  totalValue: { fontWeight: "700", fontSize: 15 },
  peakRow: { backgroundColor: c.bg2, borderRadius: 10, padding: 12, marginBottom: 16, gap: 4 },
  peakLabel: { color: c.textMuted, fontSize: 13 },
  tableHeader: { flexDirection: "row", paddingVertical: 8, borderBottomWidth: 1, borderColor: c.borderMid, marginBottom: 4 },
  tableHeaderCell: { flex: 1, color: c.textDim, fontSize: 11, fontWeight: "600", textTransform: "uppercase", textAlign: "center" },
  monthRow: { flexDirection: "row", paddingVertical: 10, borderBottomWidth: 1, borderColor: c.border },
  monthName: { flex: 1, color: c.text, fontSize: 13, textAlign: "center" },
  cell: { flex: 1, fontSize: 13, textAlign: "center", fontVariant: ["tabular-nums"] },
  errorText: { color: c.expense },
  retryBtn: { marginTop: 8, paddingHorizontal: 20, paddingVertical: 8, backgroundColor: c.bg2, borderRadius: 8 },
  retryText: { color: c.text },
});
