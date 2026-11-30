import Ionicons from "@expo/vector-icons/Ionicons";
import { RateTicker } from "@/components/RateTicker";
import { NotificationBell, NotificationInboxProvider } from "@/features/notifications/NotificationInbox";
import { Tabs } from "expo-router";
import { Image, Text, View } from "react-native";
import { colors as c } from "@/lib/theme/tokens";

export default function AppLayout() {
  return (
    <NotificationInboxProvider><Tabs
      initialRouteName="index"
      screenOptions={{
        headerShown: true,
        headerTitle: () => <View style={{ flexDirection: "row", alignItems: "center", gap: 7 }}>
          <Image source={require("../../assets/life-admin-icon.png")} accessibilityLabel="Life Admin" style={{ width: 32, height: 32, borderRadius: 8 }} />
          <Text style={{ color: c.textWhite, fontSize: 16, fontWeight: "700" }}>life-admin</Text>
        </View>,
        headerStyle: { backgroundColor: c.brand, height: 98 },
        headerTintColor: c.textWhite,
        headerRight: () => <View style={{ flexDirection: "row", alignItems: "center" }}><RateTicker /><NotificationBell /></View>,
        tabBarStyle: { backgroundColor: c.bg1, borderTopColor: c.bg2, paddingTop: 6, height: 64 },
        tabBarShowLabel: false,
        tabBarActiveTintColor: c.primaryLight,
        tabBarInactiveTintColor: c.textDim,
      }}
    >
      <Tabs.Screen name="transactions" options={{ title: "Movimientos", tabBarIcon: ({ color, size }) => <Ionicons name="swap-horizontal-outline" color={color} size={size} /> }} />
      <Tabs.Screen name="savings" options={{ title: "Ahorros", tabBarIcon: ({ color, size }) => <Ionicons name="mail-open-outline" color={color} size={size} /> }} />
      <Tabs.Screen name="index" options={{ title: "Inicio", tabBarAccessibilityLabel: "Inicio", tabBarIcon: ({ focused }) => <Image source={require("../../assets/life-admin-icon.png")} style={{ width: 36, height: 36, borderRadius: 10, borderWidth: 2, borderColor: focused ? c.primaryLight : "transparent", opacity: focused ? 1 : 0.7 }} /> }} />
      <Tabs.Screen name="planning" options={{ title: "Presupuestos", tabBarIcon: ({ color, size }) => <Ionicons name="calendar-outline" color={color} size={size} /> }} />
      <Tabs.Screen name="profile" options={{ title: "Perfil", tabBarIcon: ({ color, size }) => <Ionicons name="person-outline" color={color} size={size} /> }} />
      {/* Accounts and reports are accessed from Profile. */}
      <Tabs.Screen name="finance" options={{ title: "Cuentas", href: null }} />
      <Tabs.Screen name="reports" options={{ href: null }} />
      <Tabs.Screen name="notifications" options={{ href: null }} />
      <Tabs.Screen name="new-category" options={{ href: null }} />
      <Tabs.Screen name="categories" options={{ href: null }} />
    </Tabs></NotificationInboxProvider>
  );
}
