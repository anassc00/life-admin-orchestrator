import { useState } from "react";
import { ActivityIndicator, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";

import { createExpenseCategory } from "@/lib/api/client";
import { useCategories } from "@/features/finance/useFinance";
import { colors as c } from "@/lib/theme/tokens";

export default function NewCategoryScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ parentId?: string; returnTo?: string }>();
  const { categories } = useCategories();
  const [name, setName] = useState("");
  const [parentId, setParentId] = useState(params.parentId ?? "");
  const [fixed, setFixed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
        <Text style={styles.helper}>Elige si será una categoría principal o una subcategoría dentro de otra.</Text>
        <View style={styles.chips}>
          <Pressable style={[styles.chip, !parentId && styles.active]} onPress={() => setParentId("")}><Text style={styles.chipText}>Principal (sin superior)</Text></Pressable>
          {categories.filter((category) => !category.parent_category_id).map((category) => (
            <Pressable key={category.category_id} style={[styles.chip, parentId === category.category_id && styles.active]} onPress={() => setParentId(category.category_id)}><Text style={styles.chipText}>Subcategoría de {category.name}</Text></Pressable>
          ))}
        </View>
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
  error: { color: c.expense, marginBottom: 12 },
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
