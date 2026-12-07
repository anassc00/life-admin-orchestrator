import { colors as c } from "@/lib/theme/tokens";

/** Shared semantic text styles used consistently across the app. */
export const errorText = {
  color: c.danger,
  fontWeight: "700" as const,
};

export const successText = {
  color: c.income,
  fontWeight: "700" as const,
};
