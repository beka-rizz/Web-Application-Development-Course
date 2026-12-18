import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchCurrentUser, login, logout, signup } from "./api/auth.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [bootError, setBootError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const next = await fetchCurrentUser();
      setUser(next);
      setBootError("");
      return next;
    } catch (error) {
      setUser(null);
      setBootError(error.status === 401 ? "" : error.message);
      return null;
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    refresh().finally(() => {
      if (!cancelled) setReady(true);
    });
    return () => {
      cancelled = true;
    };
  }, [refresh]);

  useEffect(() => {
    function onUnauthorized() {
      setUser(null);
    }
    window.addEventListener("streakline:unauthorized", onUnauthorized);
    return () => window.removeEventListener("streakline:unauthorized", onUnauthorized);
  }, []);

  const signIn = useCallback(async (body) => {
    const next = await login(body);
    setUser(next);
    setBootError("");
    return next;
  }, []);

  const signUp = useCallback(async (body) => {
    const next = await signup(body);
    setUser(next);
    setBootError("");
    return next;
  }, []);

  const signOut = useCallback(async () => {
    try {
      await logout();
    } catch (error) {
      if (error.status !== 401) throw error;
    }
    setUser(null);
    navigate("/");
  }, [navigate]);

  const value = useMemo(
    () => ({ user, ready, bootError, refresh, signIn, signUp, signOut }),
    [user, ready, bootError, refresh, signIn, signUp, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
