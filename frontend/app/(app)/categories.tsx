import Ionicons from "@expo/vector-icons/Ionicons";
import { useRouter } from "expo-router";
import { ActivityIndicator, FlatList, Pressable, StyleSheet, Text, View } from "react-native";

import { useCategories } from "@/features/finance/useFinance";
import type { Category } from "@/lib/api/types";
import { colors as c } from "@/lib/theme/tokens";

function CategoryGroup({ category, children, onAdd }: { category: Category; children: Category[]; onAdd: () => void }) {
  return (
    <View style={styles.group}>
      <View style={styles.groupHeader}>
        <Text style={styles.categoryName}>{category.name}</Text>
        <Pressable style={styles.addButton} onPress={onAdd} accessibilityLabel={`Crear subcategoría de ${category.name}`}>
          <Ionicons name="add" size={20} color={c.primaryLight} />
        </Pressable>
      </View>
      {children.length > 0 ? children.map((child) => <Text key={child.category_id} style={styles.subcategory}>↳ {child.name}</Text>) : <Text style={styles.emptySubcategory}>Sin subcategorías</Text>}
    </View>
  );
}

export default function CategoriesScreen() {
  const router = useRouter();
  const { categories, loading, error, refresh } = useCategories();
  const parents = categories.filter((category) => !category.parent_category_id);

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
          </>
        }
        renderItem={({ item }) => <CategoryGroup category={item} children={categories.filter((category) => category.parent_category_id === item.category_id)} onAdd={() => router.push({ pathname: "/(app)/new-category", params: { parentId: item.category_id } })} />}
        ListEmptyComponent={<Text style={styles.empty}>Todavía no tienes categorías.</Text>}
      />
      <Pressable style={styles.fab} onPress={() => router.push("/(app)/new-category")} accessibilityLabel="Crear categoría principal">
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
  categoryName: { color: c.text, fontSize: 16, fontWeight: "700" },
  subcategory: { color: c.textSoft, marginTop: 12, paddingLeft: 6 },
  emptySubcategory: { color: c.textMuted, fontSize: 13, marginTop: 10 },
  addButton: { width: 32, height: 32, borderRadius: 16, borderWidth: 1, borderColor: c.primaryLight, justifyContent: "center", alignItems: "center" },
  empty: { color: c.textMuted, textAlign: "center", marginTop: 36 },
  fab: { position: "absolute", right: 24, bottom: 28, width: 56, height: 56, borderRadius: 28, backgroundColor: c.primary, justifyContent: "center", alignItems: "center", elevation: 8 },
});
