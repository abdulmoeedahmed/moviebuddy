import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { setAuthToken, setUnauthorizedHandler } from '../api/client.js';
import { authApi } from '../api/moviebuddy.js';

// Holds the signed-in user and their token for the whole app.
// The token is kept in localStorage so a page refresh keeps you signed in.
// Expired/invalid tokens (any 401 from the API) sign the user out automatically.

const STORAGE_KEY = 'moviebuddy.token';
const AuthContext = createContext(null);

function readToken() {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function writeToken(token) {
  try {
    if (token) localStorage.setItem(STORAGE_KEY, token);
    else localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* storage unavailable (private mode) - session lasts until refresh */
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => {
    const saved = readToken();
    setAuthToken(saved); // before any child component fires a request
    return saved;
  });
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(Boolean(token));

  const saveSession = useCallback((newToken, newUser) => {
    writeToken(newToken);
    setAuthToken(newToken);
    setToken(newToken);
    setUser(newUser);
  }, []);

  const logout = useCallback(() => saveSession(null, null), [saveSession]);

  useEffect(() => {
    setUnauthorizedHandler(logout);
    return () => setUnauthorizedHandler(null);
  }, [logout]);

  // Restore the user from a saved token on first load.
  useEffect(() => {
    if (!token || user) {
      setChecking(false);
      return;
    }
    let cancelled = false;
    authApi
      .me()
      .then((me) => !cancelled && setUser(me))
      .catch(() => !cancelled && logout())
      .finally(() => !cancelled && setChecking(false));
    return () => {
      cancelled = true;
    };
  }, [token, user, logout]);

  const login = useCallback(
    async (email, password) => {
      const res = await authApi.login(email, password);
      saveSession(res.access_token, res.user);
      return res.user;
    },
    [saveSession]
  );

  const register = useCallback(
    async (data) => {
      const res = await authApi.register(data);
      saveSession(res.access_token, res.user);
      return res.user;
    },
    [saveSession]
  );

  const value = useMemo(
    () => ({ user, isAuthenticated: Boolean(user), checking, login, register, logout }),
    [user, checking, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
