/**
 * Design tokens for Life Admin — TypeScript mirror of tokens.css (ST5).
 * Single source of truth for colors shared between the web CSS and the
 * React Native / Expo app. Three themes: dark-purple (default), light,
 * midnight.
 *
 * Usage:
 *   import { colors } from '@/lib/theme/tokens'; // default dark-purple
 *   import { themes, ThemeName } from '@/lib/theme/tokens'; // theme-aware
 */

export type ThemeName = "dark-purple" | "light" | "midnight";

export interface ColorTokens {
  // Brand
  primary: string;
  primaryHover: string;
  primaryLight: string;
  primaryDim: string;
  primaryBorder: string;
  // Backgrounds
  bg1: string;
  bg2: string;
  bg3: string;
  surface: string;
  surfaceHover: string;
  surfaceStrong: string;
  modalBg: string;
  // Borders
  border: string;
  borderSoft: string;
  borderMid: string;
  borderStrong: string;
  // Text
  text: string;
  textMuted: string;
  textDim: string;
  textWhite: string;
  textSoft: string;
  // Semantic — income
  income: string;
  incomeBg: string;
  incomeBorder: string;
  // Semantic — expense
  expense: string;
  expenseBg: string;
  expenseBorder: string;
  // Semantic — savings
  savings: string;
  savingsBg: string;
  savingsBorder: string;
  // Semantic — exchange
  exchange: string;
  exchangeBg: string;
  exchangeBorder: string;
  // Semantic — info
  info: string;
  infoBg: string;
  infoBorder: string;
  // Semantic — danger
  danger: string;
  dangerHover: string;
}

export const darkPurple: ColorTokens = {
  primary: "#7c6ff7",
  primaryHover: "#6a5fe5",
  primaryLight: "#a78bfa",
  primaryDim: "rgba(124, 111, 247, 0.08)",
  primaryBorder: "rgba(124, 111, 247, 0.3)",
  bg1: "#0f0c29",
  bg2: "#302b63",
  bg3: "#24243e",
  surface: "rgba(255, 255, 255, 0.04)",
  surfaceHover: "rgba(255, 255, 255, 0.06)",
  surfaceStrong: "rgba(255, 255, 255, 0.08)",
  modalBg: "#1a1730",
  border: "rgba(255, 255, 255, 0.07)",
  borderSoft: "rgba(255, 255, 255, 0.08)",
  borderMid: "rgba(255, 255, 255, 0.1)",
  borderStrong: "rgba(255, 255, 255, 0.12)",
  text: "#e0e0f0",
  textMuted: "#9090b0",
  textDim: "#6060a0",
  textWhite: "#ffffff",
  textSoft: "#c0c0d8",
  income: "#34d399",
  incomeBg: "rgba(52, 211, 153, 0.12)",
  incomeBorder: "rgba(52, 211, 153, 0.25)",
  expense: "#f87171",
  expenseBg: "rgba(248, 113, 113, 0.12)",
  expenseBorder: "rgba(248, 113, 113, 0.25)",
  savings: "#a78bfa",
  savingsBg: "rgba(124, 111, 247, 0.15)",
  savingsBorder: "rgba(124, 111, 247, 0.3)",
  exchange: "#fbbf24",
  exchangeBg: "rgba(251, 191, 36, 0.12)",
  exchangeBorder: "rgba(251, 191, 36, 0.25)",
  info: "#60a5fa",
  infoBg: "rgba(96, 165, 250, 0.12)",
  infoBorder: "rgba(96, 165, 250, 0.25)",
  danger: "#ef4444",
  dangerHover: "#dc2626",
};

export const light: ColorTokens = {
  primary: "#5b58e0",
  primaryHover: "#4a47c8",
  primaryLight: "#7c6ff7",
  primaryDim: "rgba(91, 88, 224, 0.08)",
  primaryBorder: "rgba(91, 88, 224, 0.3)",
  bg1: "#f0f0ff",
  bg2: "#eaeaff",
  bg3: "#f5f5ff",
  surface: "rgba(0, 0, 0, 0.03)",
  surfaceHover: "rgba(0, 0, 0, 0.05)",
  surfaceStrong: "rgba(0, 0, 0, 0.06)",
  modalBg: "#ffffff",
  border: "rgba(0, 0, 0, 0.07)",
  borderSoft: "rgba(0, 0, 0, 0.08)",
  borderMid: "rgba(0, 0, 0, 0.1)",
  borderStrong: "rgba(0, 0, 0, 0.15)",
  text: "#1a1a2e",
  textMuted: "#4a4a6a",
  textDim: "#6a6a8a",
  textWhite: "#1a1a2e",
  textSoft: "#3a3a5a",
  income: "#059669",
  incomeBg: "rgba(5, 150, 105, 0.1)",
  incomeBorder: "rgba(5, 150, 105, 0.25)",
  expense: "#dc2626",
  expenseBg: "rgba(220, 38, 38, 0.1)",
  expenseBorder: "rgba(220, 38, 38, 0.25)",
  savings: "#5b58e0",
  savingsBg: "rgba(91, 88, 224, 0.12)",
  savingsBorder: "rgba(91, 88, 224, 0.3)",
  exchange: "#d97706",
  exchangeBg: "rgba(217, 119, 6, 0.1)",
  exchangeBorder: "rgba(217, 119, 6, 0.25)",
  info: "#2563eb",
  infoBg: "rgba(37, 99, 235, 0.1)",
  infoBorder: "rgba(37, 99, 235, 0.25)",
  danger: "#dc2626",
  dangerHover: "#b91c1c",
};

export const midnight: ColorTokens = {
  primary: "#7c6ff7",
  primaryHover: "#6a5fe5",
  primaryLight: "#a78bfa",
  primaryDim: "rgba(124, 111, 247, 0.06)",
  primaryBorder: "rgba(124, 111, 247, 0.25)",
  bg1: "#000000",
  bg2: "#080818",
  bg3: "#050512",
  surface: "rgba(255, 255, 255, 0.025)",
  surfaceHover: "rgba(255, 255, 255, 0.045)",
  surfaceStrong: "rgba(255, 255, 255, 0.06)",
  modalBg: "#0a0a18",
  border: "rgba(255, 255, 255, 0.05)",
  borderSoft: "rgba(255, 255, 255, 0.06)",
  borderMid: "rgba(255, 255, 255, 0.08)",
  borderStrong: "rgba(255, 255, 255, 0.1)",
  text: "#c8c8e0",
  textMuted: "#5a5a8a",
  textDim: "#3a3a60",
  textWhite: "#e0e0f0",
  textSoft: "#9090b8",
  income: "#22d37c",
  incomeBg: "rgba(34, 211, 124, 0.1)",
  incomeBorder: "rgba(34, 211, 124, 0.2)",
  expense: "#f06060",
  expenseBg: "rgba(240, 96, 96, 0.1)",
  expenseBorder: "rgba(240, 96, 96, 0.2)",
  savings: "#9a7ff5",
  savingsBg: "rgba(154, 127, 245, 0.12)",
  savingsBorder: "rgba(154, 127, 245, 0.25)",
  exchange: "#e8a820",
  exchangeBg: "rgba(232, 168, 32, 0.1)",
  exchangeBorder: "rgba(232, 168, 32, 0.2)",
  info: "#5090e8",
  infoBg: "rgba(80, 144, 232, 0.1)",
  infoBorder: "rgba(80, 144, 232, 0.2)",
  danger: "#e04040",
  dangerHover: "#c83030",
};

export const themes: Record<ThemeName, ColorTokens> = {
  "dark-purple": darkPurple,
  light,
  midnight,
};

/** Default theme — mirrors the web default (dark-purple). */
export const defaultTheme: ThemeName = "dark-purple";

/** Convenience re-export: import { colors } for the default theme. */
export const colors: ColorTokens = darkPurple;
