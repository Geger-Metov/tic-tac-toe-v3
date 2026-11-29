import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api, setAuthLostHandler, tokenStore } from "../api/client";
import type { User } from "../api/types";
import { AuthContext, PostSignupLoginError } from "./auth-context";
import type { AuthStatus } from "./auth-context";

export function AuthProvider({ children }: { children: ReactNode }) {
  // No tokens: start as anonymous to avoid flashing the loading screen.
  const [status, setStatus] = useState<AuthStatus>(() =>
    tokenStore.has() ? "loading" : "anonymous",
  );
  const [user, setUser] = useState<User | null>(null);

  const logout = useCallback(() => {
    tokenStore.clear();
    // Forget saved game ids so the next user on this browser starts clean.
    try {
      const keys: string[] = [];
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key !== null && key.startsWith("ttt.game")) keys.push(key);
      }
      keys.forEach((key) => localStorage.removeItem(key));
    } catch {
      /* storage unavailable */
    }
    setUser(null);
    setStatus("anonymous");
  }, []);

  // On page load, if tokens are saved, find out who we are. An expired access
  // token is refreshed automatically inside api.me().
  useEffect(() => {
    let cancelled = false;
    if (!tokenStore.has()) return;
    api
      .me()
      .then((me) => {
        if (cancelled) return;
        setUser(me);
        setStatus("authenticated");
      })
      .catch(() => {
        if (cancelled) return;
        // A 401 has already cleared the tokens; on a network error just show
        // the login form.
        setStatus("anonymous");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // The session could not be refreshed in any request: log out.
  useEffect(() => {
    setAuthLostHandler(logout);
    return () => setAuthLostHandler(null);
  }, [logout]);

  // Another tab changed the session: follow a logout, or switch user if a
  // different account logged in there.
  const userId = user?.id ?? null;
  useEffect(() => {
    let unmounted = false;
    const onStorage = (e: StorageEvent) => {
      if (e.key !== tokenStore.accessKey) return;
      if (e.newValue === null) {
        logout();
      } else if (status === "authenticated") {
        api
          .me()
          .then((me) => {
            if (!unmounted && me.id !== userId) setUser(me);
          })
          .catch(() => {
            /* ignore: the next request will sort out the session */
          });
      }
    };
    window.addEventListener("storage", onStorage);
    return () => {
      unmounted = true;
      window.removeEventListener("storage", onStorage);
    };
  }, [logout, status, userId]);

  const login = useCallback(async (loginName: string, password: string) => {
    await api.login(loginName, password);
    setUser(await api.me());
    setStatus("authenticated");
  }, []);

  const register = useCallback(
    async (loginName: string, password: string) => {
      await api.signup(loginName, password);
      try {
        await login(loginName, password);
      } catch (err) {
        // The account exists now; retrying signup would fail with 409.
        throw new PostSignupLoginError("Login after signup failed", {
          cause: err,
        });
      }
    },
    [login],
  );

  const value = useMemo(
    () => ({ status, user, login, register, logout }),
    [status, user, login, register, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
