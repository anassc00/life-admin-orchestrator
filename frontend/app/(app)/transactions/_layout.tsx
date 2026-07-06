import { Stack } from "expo-router";
import { colors as c } from "@/lib/theme/tokens";

export default function TransactionsLayout() {
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: c.bg1 },
        headerTintColor: c.text,
        contentStyle: { backgroundColor: c.bg1 },
      }}
    />
  );
}
