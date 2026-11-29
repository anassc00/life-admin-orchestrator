/**
 * Design tokens for Life Admin — TypeScript mirror of tokens.css (ST5).
 * Single source of truth for colors shared between the web CSS and the
 * React Native / Expo app. The Cherry Cola theme keeps the historical
 * dark-purple key for API compatibility; light and midnight remain optional.
 *
 * Usage:
 *   import { colors } from '@/lib/theme/tokens'; // default Cherry Cola
 *   import { themes, ThemeName } from '@/lib/theme/tokens'; // theme-aware
 */

export type ThemeName = "dark-purple" | "light" | "midnight";

export interface ColorTokens {
  // Brand and action contrast
  brand: string;
  onPrimary: string;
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
  onPrimary: "#260F1D",
  brand: "#681D3D",
  primary: "#8DB600",
  primaryHover: "#A7C636",
  primaryLight: "#B8D94F",
  primaryDim: "rgba(141, 182, 0, 0.14)",
  primaryBorder: "rgba(141, 182, 0, 0.45)",
  bg1: "#260F1D",
  bg2: "#3B182D",
  bg3: "#4E203B",
  surface: "rgba(255, 255, 255, 0.04)",
  surfaceHover: "rgba(255, 255, 255, 0.06)",
  surfaceStrong: "rgba(255, 255, 255, 0.08)",
  modalBg: "#3B182D",
  border: "rgba(255, 255, 255, 0.07)",
  borderSoft: "rgba(255, 255, 255, 0.08)",
  borderMid: "rgba(255, 255, 255, 0.1)",
  borderStrong: "rgba(255, 255, 255, 0.12)",
  text: "#F5E9EF",
  textMuted: "#C8A6B8",
  textDim: "#AC8399",
  textWhite: "#ffffff",
  textSoft: "#E2C5D4",
  income: "#8DB600",
  incomeBg: "rgba(141, 182, 0, 0.14)",
  incomeBorder: "rgba(141, 182, 0, 0.3)",
  expense: "#f87171",
  expenseBg: "rgba(248, 113, 113, 0.12)",
  expenseBorder: "rgba(248, 113, 113, 0.25)",
  savings: "#A7C636",
  savingsBg: "rgba(141, 182, 0, 0.15)",
  savingsBorder: "rgba(141, 182, 0, 0.3)",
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
  onPrimary: "#FFFFFF",
  brand: "#681D3D",
  primary: "#4F6800",
  primaryHover: "#415600",
  primaryLight: "#4F6800",
  primaryDim: "rgba(141, 182, 0, 0.12)",
  primaryBorder: "rgba(79, 104, 0, 0.35)",
  bg1: "#FFF7F8",
  bg2: "#F9EDEF",
  bg3: "#FFFDFD",
  surface: "rgba(0, 0, 0, 0.03)",
  surfaceHover: "rgba(0, 0, 0, 0.05)",
  surfaceStrong: "rgba(0, 0, 0, 0.06)",
  modalBg: "#ffffff",
  border: "rgba(0, 0, 0, 0.07)",
  borderSoft: "rgba(0, 0, 0, 0.08)",
  borderMid: "rgba(0, 0, 0, 0.1)",
  borderStrong: "rgba(0, 0, 0, 0.15)",
  text: "#301422",
  textMuted: "#674A5A",
  textDim: "#765C69",
  textWhite: "#301422",
  textSoft: "#503143",
  income: "#4F6800",
  incomeBg: "rgba(141, 182, 0, 0.1)",
  incomeBorder: "rgba(110, 143, 0, 0.25)",
  expense: "#dc2626",
  expenseBg: "rgba(220, 38, 38, 0.1)",
  expenseBorder: "rgba(220, 38, 38, 0.25)",
  savings: "#4F6800",
  savingsBg: "rgba(141, 182, 0, 0.12)",
  savingsBorder: "rgba(110, 143, 0, 0.3)",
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
  onPrimary: "#260F1D",
  brand: "#681D3D",
  primary: "#8DB600",
  primaryHover: "#A7C636",
  primaryLight: "#B8D94F",
  primaryDim: "rgba(141, 182, 0, 0.14)",
  primaryBorder: "rgba(141, 182, 0, 0.45)",
  bg1: "#10060C",
  bg2: "#20101B",
  bg3: "#2D1423",
  surface: "rgba(255, 255, 255, 0.025)",
  surfaceHover: "rgba(255, 255, 255, 0.045)",
  surfaceStrong: "rgba(255, 255, 255, 0.06)",
  modalBg: "#2D1423",
  border: "rgba(255, 255, 255, 0.05)",
  borderSoft: "rgba(255, 255, 255, 0.06)",
  borderMid: "rgba(255, 255, 255, 0.08)",
  borderStrong: "rgba(255, 255, 255, 0.1)",
  text: "#F0E0E9",
  textMuted: "#C2A0B4",
  textDim: "#A78298",
  textWhite: "#e0e0f0",
  textSoft: "#DABDD0",
  income: "#A7C636",
  incomeBg: "rgba(141, 182, 0, 0.1)",
  incomeBorder: "rgba(141, 182, 0, 0.2)",
  expense: "#f06060",
  expenseBg: "rgba(240, 96, 96, 0.1)",
  expenseBorder: "rgba(240, 96, 96, 0.2)",
  savings: "#A7C636",
  savingsBg: "rgba(141, 182, 0, 0.12)",
  savingsBorder: "rgba(141, 182, 0, 0.25)",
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

/** Default theme — Cherry Cola, exposed through the legacy dark-purple key. */
export const defaultTheme: ThemeName = "dark-purple";

/** Convenience re-export: import { colors } for the default theme. */
export const colors: ColorTokens = darkPurple;
