"use client";

import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from "react";
import { apiLogin, apiRegister } from "@/lib/api";

type AuthContextType = {
  token: string | null;
  login: (username: string, password: string) => Promise<string | null>;
  register: (username: string, password: string, displayName: string) => Promise<string | null>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextType | null>(null);

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be inside AuthProvider");
  return ctx;
};

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    setToken(sessionStorage.getItem("token"));
  }, []);

  const login = useCallback(async (username: string, password: string): Promise<string | null> => {
    const result = await apiLogin(username, password);
    if ("error" in result) return result.error;
    sessionStorage.setItem("token", result.token);
    setToken(result.token);
    return null;
  }, []);

  const register = useCallback(async (username: string, password: string, displayName: string): Promise<string | null> => {
    const result = await apiRegister(username, password, displayName);
    if ("error" in result) return result.error;
    sessionStorage.setItem("token", result.token);
    setToken(result.token);
    return null;
  }, []);

  const logout = useCallback(async () => {
    if (token) {
      await fetch("/api/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => {});
    }
    sessionStorage.removeItem("token");
    setToken(null);
  }, [token]);

  return (
    <AuthContext.Provider value={{ token, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};
