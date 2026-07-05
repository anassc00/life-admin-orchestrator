import { Stack } from "expo-router";

export default function FinanceLayout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: "#1e1040" },
        headerTintColor: "#fff",
        contentStyle: { backgroundColor: "#1e1040" },
      }}
    />
  );
}
