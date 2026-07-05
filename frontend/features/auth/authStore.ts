/**
 * Auth state — minimal store using React Context + useReducer.
 * For more complex state, swap in Zustand or Redux Toolkit.
 */
import { createContext, useContext, useReducer, useEffect } from "react";

import { getToken, getMe, login as apiLogin, logout as apiLogout } from "@/lib/api/client";
import type { UserResponse } from "@/lib/api/types";

// ---------- State ----------

type AuthStatus = "loading" | "authenticated" | "unauthenticated";

export interface AuthState {
  status: AuthStatus;
  user: UserResponse | null;
  error: string | null;
}

type AuthAction =
  | { type: "LOAD_START" }
  | { type: "AUTHENTICATED"; user: UserResponse }
  | { type: "UNAUTHENTICATED" }
  | { type: "ERROR"; error: string };

function reducer(state: AuthState, action: AuthAction): AuthState {
  switch (action.type) {
    case "LOAD_START":
      return { ...state, status: "loading", error: null };
    case "AUTHENTICATED":
      return { status: "authenticated", user: action.user, error: null };
    case "UNAUTHENTICATED":
      return { status: "unauthenticated", user: null, error: null };
    case "ERROR":
      return { ...state, status: "unauthenticated", error: action.error };
  }
}

const initialState: AuthState = { status: "loading", user: null, error: null };

// ---------- Hook ----------

export function useAuthReducer() {
  const [state, dispatch] = useReducer(reducer, initialState);

  // Bootstrap: check for stored token on app start
  useEffect(() => {
    (async () => {
      dispatch({ type: "LOAD_START" });
      try {
        const token = await getToken();
        if (!token) {
          dispatch({ type: "UNAUTHENTICATED" });
          return;
        }
        const user = await getMe();
        dispatch({ type: "AUTHENTICATED", user });
      } catch {
        dispatch({ type: "UNAUTHENTICATED" });
      }
    })();
  }, []);

  async function signIn(email: string, password: string) {
    dispatch({ type: "LOAD_START" });
    try {
      const result = await apiLogin(email, password);
      dispatch({
        type: "AUTHENTICATED",
        user: {
          user_id: result.user_id,
          email: result.email,
          full_name: result.full_name,
          is_admin: false,
        },
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Login failed";
      dispatch({ type: "ERROR", error: msg });
    }
  }

  async function signOut() {
    await apiLogout();
    dispatch({ type: "UNAUTHENTICATED" });
  }

  return { state, signIn, signOut };
}

// ---------- Context (optional — use if lifting state up) ----------

export interface AuthContextValue {
  state: AuthState;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
