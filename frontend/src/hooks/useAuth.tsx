import { createContext, useContext, useCallback, useState } from "react";

export interface User {
  id: number;
  email: string;
  name?: string;
}

export interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  login: (accessToken: string, user: User) => void;
  logout: () => void;
  getUser: () => User | null;
}

export const AuthContext = createContext<AuthContextType | undefined>(
  undefined,
);

const TOKEN_KEY = "access_token";
const USER_KEY = "user";

function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

function getStoredUser(): User | null {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

/**
 * LocalStorage-backed auth state. Always called in the same order so it never
 * violates the rules of hooks, even when used as a fallback inside useAuth.
 */
export function useAuthState(): AuthContextType {
  const [user, setUser] = useState<User | null>(() => {
    return getToken() ? getStoredUser() : null;
  });

  const login = useCallback((accessToken: string, user: User) => {
    localStorage.setItem(TOKEN_KEY, accessToken);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    setUser(user);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    setUser(null);
  }, []);

  const getUser = useCallback((): User | null => {
    return getToken() ? getStoredUser() : null;
  }, []);

  return {
    user,
    isAuthenticated: !!getToken(),
    login,
    logout,
    getUser,
  };
}

/**
 * Auth hook. Reads the auth context when inside an AuthProvider, otherwise
 * falls back to standalone localStorage-backed state (useful in tests).
 * The fallback hook is always invoked to keep hook call order stable.
 */
export function useAuth(): AuthContextType {
  const ctx = useContext(AuthContext);
  const fallback = useAuthState();
  return ctx ?? fallback;
}
