import { Stack } from "expo-router";
import { colors as c } from "@/lib/theme/tokens";

export default function FinanceLayout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: c.brand },
        headerTintColor: "#fff",
        headerBackTitle: "Volver",
        contentStyle: { backgroundColor: c.bg1 },
      }}
    >
      <Stack.Screen name="index" options={{ headerShown: false }} />
      <Stack.Screen name="new-account" options={{ title: "Nueva cuenta" }} />
    </Stack>
  );
}
