import Ionicons from "@expo/vector-icons/Ionicons";
import { Tabs } from "expo-router";
import { colors as c } from "@/lib/theme/tokens";

export default function AppLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarStyle: { backgroundColor: c.bg1, borderTopColor: c.bg2 },
        tabBarActiveTintColor: c.primaryLight,
        tabBarInactiveTintColor: c.textDim,
      }}
    >
      <Tabs.Screen name="index" options={{ title: "Dashboard" }} />
      <Tabs.Screen name="transactions" options={{ title: "Transactions" }} />
      <Tabs.Screen name="finance" options={{ title: "Accounts" }} />
      <Tabs.Screen name="savings" options={{ title: "Ahorros", tabBarIcon: ({ color, size }) => <Ionicons name="mail-open-outline" color={color} size={size} /> }} />
      <Tabs.Screen name="profile" options={{ title: "Profile" }} />
      {/* Reports is accessible from Profile — not a standalone tab */}
      <Tabs.Screen name="reports" options={{ href: null }} />
    </Tabs>
  );
}
