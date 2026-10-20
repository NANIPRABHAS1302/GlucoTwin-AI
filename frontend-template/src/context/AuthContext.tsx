import React, { createContext, useContext, useState, useEffect } from 'react';
import { ApiClient, AuthUser } from '@/api/client';

interface AuthContextType {
  user: AuthUser | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(ApiClient.getUser());
  const [token, setToken] = useState<string | null>(ApiClient.getToken());

  useEffect(() => {
    if (token && !user) {
      ApiClient.getMe()
        .then((fetchedUser) => {
          setUser(fetchedUser);
        })
        .catch(() => {
          ApiClient.clearSession();
          setUser(null);
          setToken(null);
        });
    }
  }, [token, user]);

  const login = async (username: string, password: string) => {
    const res = await ApiClient.login(username, password);
    setToken(res.access_token);
    setUser(res.user);
  };

  const logout = () => {
    ApiClient.clearSession();
    setUser(null);
    setToken(null);
  };

  const refreshUser = async () => {
    try {
      const updated = await ApiClient.getMe();
      setUser(updated);
    } catch {
      logout();
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token && !!user,
        login,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
};
