import Ionicons from "@expo/vector-icons/Ionicons";
import { useRouter } from "expo-router";
import { useState } from "react";
import { ActivityIndicator, Alert, FlatList, Pressable, StyleSheet, Text, View } from "react-native";

import { useCategories } from "@/features/finance/useFinance";
import { deleteExpenseCategory } from "@/lib/api/client";
import type { Category } from "@/lib/api/types";
import { colors as c } from "@/lib/theme/tokens";

function CategoryGroup({ category, children, onAdd, onDelete }: { category: Category; children: Category[]; onAdd: () => void; onDelete: (category: Category) => void }) {
  return (
    <View style={styles.group}>
      <View style={styles.groupHeader}>
        <Text style={styles.categoryName}>{category.name}</Text>
        <View style={styles.actions}>
          <Pressable style={styles.addButton} onPress={onAdd} accessibilityLabel={`Crear subcategoría de ${category.name}`}>
            <Ionicons name="add" size={20} color={c.primaryLight} />
          </Pressable>
          <Pressable style={styles.deleteButton} onPress={() => onDelete(category)} accessibilityLabel={`Eliminar categoría ${category.name}`}>
            <Ionicons name="trash-outline" size={18} color={c.expense} />
          </Pressable>
        </View>
      </View>
      {children.length > 0 ? children.map((child) => <View key={child.category_id} style={styles.subcategoryRow}><Text style={styles.subcategory}>↳ {child.name}</Text><Pressable onPress={() => onDelete(child)} accessibilityLabel={`Eliminar subcategoría ${child.name}`}><Ionicons name="trash-outline" size={17} color={c.expense} /></Pressable></View>) : <Text style={styles.emptySubcategory}>Sin subcategorías</Text>}
    </View>
  );
}

export default function CategoriesScreen() {
  const router = useRouter();
  const { categories, loading, error, refresh } = useCategories();
  const [actionError, setActionError] = useState<string | null>(null);
  const parents = categories.filter((category) => !category.parent_category_id);

  function confirmDelete(category: Category) {
    Alert.alert(
      `Eliminar ${category.parent_category_id ? "subcategoría" : "categoría"}`,
      `¿Seguro que quieres eliminar «${category.name}»? Esta acción no se puede deshacer.`,
      [
        { text: "Cancelar", style: "cancel" },
        { text: "Eliminar", style: "destructive", onPress: () => void removeCategory(category) },
      ],
    );
  }

  async function removeCategory(category: Category) {
    setActionError(null);
    try {
      await deleteExpenseCategory(category.category_id);
      await refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "No se pudo eliminar la categoría.");
    }
  }

  if (loading) {
    return <View style={styles.center}><ActivityIndicator color={c.primaryLight} size="large" /></View>;
  }

  return (
    <View style={styles.container}>
      <FlatList
        data={parents}
        keyExtractor={(category) => category.category_id}
        contentContainerStyle={styles.content}
        onRefresh={refresh}
        refreshing={loading}
        ListHeaderComponent={
          <>
            <Text style={styles.heading}>Categorías</Text>
            <Text style={styles.helper}>Crea categorías principales y sus subcategorías para organizar tus gastos.</Text>
            {error ? <Text style={styles.error}>{error}</Text> : null}
            {actionError ? <Text style={styles.error}>{actionError}</Text> : null}
          </>
        }
        renderItem={({ item }) => <CategoryGroup category={item} children={categories.filter((category) => category.parent_category_id === item.category_id)} onAdd={() => router.push({ pathname: "/(app)/new-category", params: { parentId: item.category_id, returnTo: "categories" } })} onDelete={confirmDelete} />}
        ListEmptyComponent={<Text style={styles.empty}>Todavía no tienes categorías.</Text>}
      />
      <Pressable style={styles.fab} onPress={() => router.push({ pathname: "/(app)/new-category", params: { returnTo: "categories" } })} accessibilityLabel="Crear categoría principal">
        <Ionicons name="add" size={30} color={c.onPrimary} />
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center", backgroundColor: c.bg1 },
  content: { padding: 20, paddingBottom: 110 },
  heading: { color: c.textWhite, fontSize: 24, fontWeight: "700", marginBottom: 8 },
  helper: { color: c.textMuted, lineHeight: 19, marginBottom: 16 },
  error: { color: c.expense, marginBottom: 12 },
  group: { backgroundColor: c.bg2, borderColor: c.border, borderWidth: 1, borderRadius: 12, padding: 15, marginBottom: 10 },
  groupHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  actions: { flexDirection: "row", alignItems: "center", gap: 8 },
  categoryName: { color: c.text, fontSize: 16, fontWeight: "700" },
  subcategory: { color: c.textSoft, marginTop: 12, paddingLeft: 6 },
  subcategoryRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  emptySubcategory: { color: c.textMuted, fontSize: 13, marginTop: 10 },
  addButton: { width: 32, height: 32, borderRadius: 16, borderWidth: 1, borderColor: c.primaryLight, justifyContent: "center", alignItems: "center" },
  deleteButton: { width: 32, height: 32, borderRadius: 16, borderWidth: 1, borderColor: c.expense, justifyContent: "center", alignItems: "center" },
  empty: { color: c.textMuted, textAlign: "center", marginTop: 36 },
  fab: { position: "absolute", right: 24, bottom: 28, width: 56, height: 56, borderRadius: 28, backgroundColor: c.primary, justifyContent: "center", alignItems: "center", elevation: 8 },
});
