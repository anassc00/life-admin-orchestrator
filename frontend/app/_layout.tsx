/**
 * Root layout — bootstraps auth and redirects to the right stack.
 */
import { useEffect } from "react";
import { Stack, useRouter, useSegments } from "expo-router";

import { AuthContext, useAuthReducer } from "@/features/auth/authStore";
import { registerDeviceForPushNotifications } from "@/features/notifications/pushRegistration";

export default function RootLayout() {
  const auth = useAuthReducer();
  const router = useRouter();
  const segments = useSegments();

  useEffect(() => {
    if (auth.state.status === "loading") return;

    const inAuthGroup = segments[0] === "(auth)";

    if (auth.state.status === "unauthenticated" && !inAuthGroup) {
      router.replace("/(auth)/login");
    } else if (auth.state.status === "authenticated" && inAuthGroup) {
      router.replace("/(app)");
    }
  }, [auth.state.status, segments, router]);

  useEffect(() => {
    if (auth.state.status !== "authenticated") return;
    registerDeviceForPushNotifications().catch(() => {
      // Push is optional; in-app notifications remain available.
    });
  }, [auth.state.status]);

  return (
    <AuthContext.Provider value={auth}>
      <Stack screenOptions={{ headerShown: false }} />
    </AuthContext.Provider>
  );
}
