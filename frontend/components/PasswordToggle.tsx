import { Pressable } from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { colors as c } from "@/lib/theme/tokens";

export function PasswordToggle({ visible, onPress }: { visible: boolean; onPress: () => void }) {
  return (
    <Pressable onPress={onPress}
      style={{ width: 48, minHeight: 48, alignItems: "center", justifyContent: "center" }}
      accessibilityRole="button"
      accessibilityLabel={visible ? "Ocultar contraseña" : "Mostrar contraseña"}
      accessibilityState={{ selected: visible }}>
      <Ionicons name={visible ? "eye-off-outline" : "eye-outline"} size={24} color={c.primaryLight} />
    </Pressable>
  );
}
