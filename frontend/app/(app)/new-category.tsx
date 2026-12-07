import { useState } from "react";
import { ActivityIndicator, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";

import { createExpenseCategory } from "@/lib/api/client";
import { useCategories } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";

export default function NewCategoryScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ parentId?: string; returnTo?: string }>();
  const { categories } = useCategories();
  const [name, setName] = useState("");
  const [fixed, setFixed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const parentId = params.parentId ?? "";
  const parentCategory = categories.find((category) => category.category_id === parentId);

  async function handleCreate() {
    if (!name.trim()) { setError("Escribe el nombre de la categoría."); return; }
    setLoading(true);
    setError(null);
    try {
      await createExpenseCategory({
        name: name.trim(),
        parent_category_id: parentId || undefined,
        is_fixed_expense: fixed,
      });
      if (params.returnTo === "categories") {
        router.replace("/(app)/categories");
      } else {
        router.back();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear la categoría.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === "ios" ? "padding" : "height"}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.heading}>Nueva categoría</Text>
        {error ? <Text style={styles.error}>{error}</Text> : null}
        <Text style={styles.label}>Nombre</Text>
        <TextInput style={styles.input} value={name} onChangeText={setName} placeholder="Ej. Farmacia" placeholderTextColor={c.textMuted} />
        <Text style={styles.label}>Tipo de categoría</Text>
        <Text style={styles.helper}>{parentCategory ? `Subcategoría de ${parentCategory.name}` : "Categoría principal"}</Text>
        <Pressable style={styles.checkbox} onPress={() => setFixed((value) => !value)}><Text style={styles.checkboxText}>{fixed ? "☑" : "☐"} Gasto fijo</Text></Pressable>
        <Pressable style={styles.submit} onPress={handleCreate} disabled={loading}>{loading ? <ActivityIndicator color={c.onPrimary} /> : <Text style={styles.submitText}>Crear categoría</Text>}</Pressable>
        <Pressable style={styles.cancel} onPress={() => router.back()}><Text style={styles.cancelText}>Cancelar</Text></Pressable>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  content: { padding: 20, paddingBottom: 40 },
  heading: { color: c.textWhite, fontSize: 24, fontWeight: "700", marginBottom: 20 },
  error: { ...errorText, marginBottom: 12 },
  label: { color: c.text, fontWeight: "600", marginBottom: 6, marginTop: 14 },
  helper: { color: c.textMuted, fontSize: 12, lineHeight: 18, marginBottom: 8 },
  input: { backgroundColor: c.bg2, borderColor: c.border, borderWidth: 1, borderRadius: 8, color: c.textWhite, padding: 12 },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: { backgroundColor: c.bg2, borderColor: c.border, borderWidth: 1, borderRadius: 20, paddingHorizontal: 12, paddingVertical: 8 },
  active: { backgroundColor: c.primaryDim, borderColor: c.primaryLight },
  chipText: { color: c.text },
  checkbox: { marginTop: 18 },
  checkboxText: { color: c.text },
  submit: { alignItems: "center", backgroundColor: c.primary, borderRadius: 9, marginTop: 26, padding: 14 },
  submitText: { color: c.onPrimary, fontWeight: "700" },
  cancel: { alignItems: "center", padding: 14 },
  cancelText: { color: c.textMuted },
});
