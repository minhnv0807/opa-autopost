import { create } from "zustand";
import { persist } from "zustand/middleware";

interface AuthState {
  token: string | null;
  username: string | null;
  setAuth: (token: string, username: string) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      username: null,
      setAuth: (token, username) => {
        localStorage.setItem("opa_autopost_token", token);
        set({ token, username });
      },
      logout: () => {
        localStorage.removeItem("opa_autopost_token");
        set({ token: null, username: null });
      },
    }),
    { name: "opa-autopost-auth" },
  ),
);
