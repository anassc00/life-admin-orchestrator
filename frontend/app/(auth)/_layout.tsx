import { Stack } from "expo-router";
import { colors as c } from "@/lib/theme/tokens";

export default function AuthLayout() {
  return (
    <Stack
      screenOptions={{
        headerShown: false,
        contentStyle: { backgroundColor: c.bg1 },
      }}
    />
  );
}
