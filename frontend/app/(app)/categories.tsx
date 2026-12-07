import Ionicons from "@expo/vector-icons/Ionicons";
import { useRouter } from "expo-router";
import { useState } from "react";
import { ActivityIndicator, Alert, FlatList, Modal, Pressable, StyleSheet, Text, View } from "react-native";

import { useCategories } from "@/features/finance/useFinance";
import { deleteExpenseCategory } from "@/lib/api/client";
import type { Category } from "@/lib/api/types";
import { colors as c } from "@/lib/theme/tokens";
import { errorText } from "@/lib/theme/sharedStyles";

function CategoryGroup({ category, onAdd, onOpen }: { category: Category; onAdd: () => void; onOpen: () => void }) {
  return (
    <Pressable style={styles.group} onPress={onOpen} accessibilityLabel={`Ver subcategorías de ${category.name}`}>
      <View style={styles.groupHeader}>
        <Text style={styles.categoryName}>{category.name}</Text>
        <View style={styles.actions}>
          <Pressable style={styles.addButton} onPress={onAdd} accessibilityLabel={`Crear subcategoría de ${category.name}`}>
            <Ionicons name="add" size={20} color={c.primaryLight} />
          </Pressable>
          <Ionicons name="chevron-forward" size={20} color={c.textMuted} />
        </View>
      </View>
    </Pressable>
  );
}

export default function CategoriesScreen() {
  const router = useRouter();
  const { categories, loading, error, refresh } = useCategories();
  const [actionError, setActionError] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<Category | null>(null);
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
      if (selectedCategory?.category_id === category.category_id) setSelectedCategory(null);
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
        renderItem={({ item }) => <CategoryGroup category={item} onAdd={() => router.push({ pathname: "/(app)/new-category", params: { parentId: item.category_id, returnTo: "categories" } })} onOpen={() => { setActionError(null); setSelectedCategory(item); }} />}
        ListEmptyComponent={<Text style={styles.empty}>Todavía no tienes categorías.</Text>}
      />
      <Pressable style={styles.fab} onPress={() => router.push({ pathname: "/(app)/new-category", params: { returnTo: "categories" } })} accessibilityLabel="Crear categoría principal">
        <Ionicons name="add" size={30} color={c.onPrimary} />
      </Pressable>
      <Modal visible={Boolean(selectedCategory)} transparent animationType="slide" onRequestClose={() => setSelectedCategory(null)}>
        <View style={styles.modalBackdrop}>
          <View style={styles.modal}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>{selectedCategory?.name}</Text>
              <Pressable onPress={() => setSelectedCategory(null)} accessibilityLabel="Cerrar subcategorías">
                <Ionicons name="close" size={24} color={c.textMuted} />
              </Pressable>
            </View>
            {actionError ? <Text style={styles.error}>{actionError}</Text> : null}
            <View style={styles.modalCategoryActions}>
              <Text style={styles.helper}>Subcategorías</Text>
              <View style={styles.actions}>
                <Pressable style={styles.addButton} onPress={() => { if (selectedCategory) { setSelectedCategory(null); router.push({ pathname: "/(app)/new-category", params: { parentId: selectedCategory.category_id, returnTo: "categories" } }); } }} accessibilityLabel="Crear subcategoría">
                  <Ionicons name="add" size={20} color={c.primaryLight} />
                </Pressable>
                {selectedCategory && <Pressable style={styles.deleteButton} onPress={() => confirmDelete(selectedCategory)} accessibilityLabel={`Eliminar categoría ${selectedCategory.name}`}>
                  <Ionicons name="trash-outline" size={18} color={c.expense} />
                </Pressable>}
              </View>
            </View>
            {selectedCategory && categories.filter((category) => category.parent_category_id === selectedCategory.category_id).map((child) => (
              <View key={child.category_id} style={styles.subcategoryRow}>
                <Text style={styles.subcategory}>{child.name}</Text>
                <Pressable onPress={() => confirmDelete(child)} accessibilityLabel={`Eliminar subcategoría ${child.name}`}>
                  <Ionicons name="trash-outline" size={19} color={c.expense} />
                </Pressable>
              </View>
            ))}
            {selectedCategory && categories.filter((category) => category.parent_category_id === selectedCategory.category_id).length === 0 && <Text style={styles.emptySubcategory}>Sin subcategorías</Text>}
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: c.bg1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center", backgroundColor: c.bg1 },
  content: { padding: 20, paddingBottom: 110 },
  heading: { color: c.textWhite, fontSize: 24, fontWeight: "700", marginBottom: 8 },
  helper: { color: c.textMuted, lineHeight: 19, marginBottom: 16 },
  error: { ...errorText, marginBottom: 12 },
  group: { backgroundColor: c.bg2, borderColor: c.border, borderWidth: 1, borderRadius: 12, padding: 15, marginBottom: 10 },
  groupHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  actions: { flexDirection: "row", alignItems: "center", gap: 8 },
  categoryName: { color: c.text, fontSize: 16, fontWeight: "700" },
  subcategory: { color: c.textSoft, marginTop: 12, paddingLeft: 6 },
  subcategoryRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  emptySubcategory: { color: c.textMuted, fontSize: 13, marginTop: 10 },
  addButton: { width: 32, height: 32, borderRadius: 16, borderWidth: 1, borderColor: c.primaryLight, justifyContent: "center", alignItems: "center" },
  deleteButton: { width: 32, height: 32, borderRadius: 16, borderWidth: 1, borderColor: c.expense, justifyContent: "center", alignItems: "center" },
  modalBackdrop: { flex: 1, backgroundColor: "rgba(0,0,0,0.65)", justifyContent: "flex-end" },
  modal: { backgroundColor: c.bg1, borderTopLeftRadius: 18, borderTopRightRadius: 18, padding: 20, maxHeight: "80%" },
  modalHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginBottom: 18 },
  modalTitle: { color: c.textWhite, fontSize: 22, fontWeight: "700" },
  modalCategoryActions: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  empty: { color: c.textMuted, textAlign: "center", marginTop: 36 },
  fab: { position: "absolute", right: 24, bottom: 28, width: 56, height: 56, borderRadius: 28, backgroundColor: c.primary, justifyContent: "center", alignItems: "center", elevation: 8 },
});
