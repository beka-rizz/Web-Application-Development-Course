import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { configureApi, getMe, login as apiLogin, signup as apiSignup } from "./api.js";

const TOKEN_KEY = "attendance_token";
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [authError, setAuthError] = useState("");
  const unauthorizedRef = useRef(() => {});

  unauthorizedRef.current = () => {
    localStorage.removeItem(TOKEN_KEY);
    setUser(null);
  };

  configureApi({
    getToken: () => localStorage.getItem(TOKEN_KEY),
    unauthorized: () => unauthorizedRef.current(),
  });

  const reload = useCallback(async () => {
    setAuthError("");
    if (!localStorage.getItem(TOKEN_KEY)) {
      setUser(null);
      setReady(true);
      return;
    }
    try {
      setUser(await getMe());
    } catch (error) {
      if (error.status === 401) {
        if (!localStorage.getItem(TOKEN_KEY)) setUser(null);
      } else {
        setAuthError(error.message || "Could not reach the API.");
      }
    } finally {
      setReady(true);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!localStorage.getItem(TOKEN_KEY)) {
        if (!cancelled) setReady(true);
        return;
      }
      try {
        const me = await getMe();
        if (!cancelled) setUser(me);
      } catch (error) {
        if (cancelled) return;
        if (error.status === 401) {
          if (!localStorage.getItem(TOKEN_KEY)) setUser(null);
        } else {
          setAuthError(error.message || "Could not reach the API.");
        }
      } finally {
        if (!cancelled) setReady(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (username, password) => {
    const data = await apiLogin({ username, password });
    localStorage.setItem(TOKEN_KEY, data.token);
    setUser(data.user);
    setAuthError("");
    return data.user;
  }, []);

  const signup = useCallback(async (body) => {
    const data = await apiSignup(body);
    localStorage.setItem(TOKEN_KEY, data.token);
    setUser(data.user);
    setAuthError("");
    return data.user;
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    setUser(null);
    setAuthError("");
  }, []);

  const updateUser = useCallback((next) => {
    setUser(next);
  }, []);

  const value = useMemo(
    () => ({ user, ready, authError, login, signup, logout, updateUser, reload }),
    [user, ready, authError, login, signup, logout, updateUser, reload],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
