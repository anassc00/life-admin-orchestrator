import Constants from "expo-constants";

// In development the app talks to the local Django server.
// In production set EXPO_PUBLIC_API_URL in your EAS secret / .env.
const ENV_URL = process.env.EXPO_PUBLIC_API_URL;

// Expo exposes the development server host at runtime, so this works on the
// current LAN instead of depending on a developer's hard-coded IP address.
const DEV_FALLBACK = (() => {
  const host = Constants.expoConfig?.hostUri?.split(":")[0] ?? "localhost";
  return `http://${host}:8001`;
})();

export const API_BASE_URL = ENV_URL ?? DEV_FALLBACK;

// Stable /api/v1/ contract for the mobile client (CP2)
export const API_V1 = `${API_BASE_URL}/api/v1`;
