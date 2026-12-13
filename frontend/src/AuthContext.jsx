import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api, setToken, setUnauthorizedHandler } from './api';

const USER_KEY = 'passline.user';
const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem(USER_KEY)); } catch { return null; }
  });

  const logout = useCallback(() => {
    setToken(null);
    localStorage.removeItem(USER_KEY);
    setUser(null);
  }, []);

  // An expired/invalid token anywhere in the app signs the user out.
  useEffect(() => setUnauthorizedHandler(logout), [logout]);

  const login = useCallback(async (email, password) => {
    const { access_token, user: u } = await api.login({ email, password });
    setToken(access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(u));
    setUser(u);
  }, []);

  const register = useCallback(async (name, email, password) => {
    await api.register({ name, email, password });
    await login(email, password);
  }, [login]);

  const value = useMemo(() => ({ user, isAdmin: user?.role === 'admin', login, register, logout }), [user, login, register, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
