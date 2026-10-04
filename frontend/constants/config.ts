import Constants from "expo-constants";

// In development the app talks to the local Django server.
// In production set EXPO_PUBLIC_API_URL in your EAS secret / .env.
const ENV_URL = process.env.EXPO_PUBLIC_API_URL;

// Expo Go on a physical device can't reach localhost — use your LAN IP.
const DEV_FALLBACK = "http://192.168.0.199:8001";

export const API_BASE_URL = ENV_URL ?? DEV_FALLBACK;

// Stable /api/v1/ contract for the mobile client (CP2)
export const API_V1 = `${API_BASE_URL}/api/v1`;
