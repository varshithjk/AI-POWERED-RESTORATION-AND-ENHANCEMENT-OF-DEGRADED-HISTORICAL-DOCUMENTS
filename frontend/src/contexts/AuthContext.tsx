import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import type { User } from '@/types';
import { authApi } from '@/api';
import {
  auth,
  googleProvider,
  signInWithPopup,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  sendPasswordResetEmail,
  updateProfile,
  onAuthStateChanged,
  type FirebaseUser,
  getFirebaseAuthErrorMessage,
} from '@/config/firebase';

interface AuthContextType {
  user: User | null;
  firebaseUser: FirebaseUser | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  loginWithGoogle: () => Promise<void>;
  register: (name: string, email: string, password: string, role?: string) => Promise<void>;
  resetPassword: (email: string) => Promise<void>;
  logout: () => Promise<void>;
  isAuthenticated: boolean;
  isAdmin: boolean;
  isResearcher: boolean;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Sync Firebase User with backend database to obtain JWT and role
  const syncWithBackend = async (
    fbUser: FirebaseUser,
    customName?: string,
    customRole?: string
  ): Promise<{ token: string; user: User }> => {
    try {
      const idToken = await fbUser.getIdToken();
      const res = await authApi.firebaseSync({
        email: fbUser.email || '',
        name: customName || fbUser.displayName || fbUser.email?.split('@')[0] || 'User',
        uid: fbUser.uid,
        idToken,
        role: customRole || 'USER',
      });
      const { access_token, user: userData } = res.data;
      setToken(access_token);
      setUser(userData);
      localStorage.setItem('auth_token', access_token);
      localStorage.setItem('auth_user', JSON.stringify(userData));
      return { token: access_token, user: userData };
    } catch (backendErr) {
      console.warn('Backend sync warning (using fallback session):', backendErr);
      const fallbackUser: User = {
        id: fbUser.uid,
        name: customName || fbUser.displayName || fbUser.email?.split('@')[0] || 'User',
        email: fbUser.email || '',
        role: (customRole as any) || 'USER',
        createdAt: new Date().toISOString(),
      };
      const idToken = await fbUser.getIdToken();
      setToken(idToken);
      setUser(fallbackUser);
      localStorage.setItem('auth_token', idToken);
      localStorage.setItem('auth_user', JSON.stringify(fallbackUser));
      return { token: idToken, user: fallbackUser };
    }
  };

  // Listen to Firebase Auth state changes with instant local hydration
  useEffect(() => {
    const savedToken = localStorage.getItem('auth_token');
    const savedUser = localStorage.getItem('auth_user');

    if (savedToken && savedUser) {
      try {
        setToken(savedToken);
        setUser(JSON.parse(savedUser));
        setIsLoading(false); // Instant 0ms hydration from local session
      } catch {
        localStorage.removeItem('auth_token');
        localStorage.removeItem('auth_user');
        setIsLoading(false);
      }
    } else {
      setIsLoading(false);
    }

    const unsubscribe = onAuthStateChanged(auth, async (fbUser) => {
      setFirebaseUser(fbUser);
      if (fbUser) {
        if (!localStorage.getItem('auth_token')) {
          await syncWithBackend(fbUser);
        }
      }
    });

    return () => unsubscribe();
  }, []);

  const login = async (email: string, password: string) => {
    try {
      const userCredential = await signInWithEmailAndPassword(auth, email, password);
      await syncWithBackend(userCredential.user);
    } catch (err: any) {
      // Fallback: If Firebase failed or user only exists in backend, attempt backend login
      if (err.code === 'auth/user-not-found' || err.code === 'auth/invalid-credential') {
        try {
          const res = await authApi.login(email, password);
          const { access_token, user: userData } = res.data;
          setToken(access_token);
          setUser(userData);
          localStorage.setItem('auth_token', access_token);
          localStorage.setItem('auth_user', JSON.stringify(userData));
          return;
        } catch {
          // Throw the formatted Firebase error message if backend fallback also fails
          throw new Error(getFirebaseAuthErrorMessage(err));
        }
      }
      throw new Error(getFirebaseAuthErrorMessage(err));
    }
  };

  const loginWithGoogle = async () => {
    try {
      const userCredential = await signInWithPopup(auth, googleProvider);
      await syncWithBackend(userCredential.user);
    } catch (err: any) {
      throw new Error(getFirebaseAuthErrorMessage(err));
    }
  };

  const register = async (name: string, email: string, password: string, role = 'USER') => {
    try {
      const userCredential = await createUserWithEmailAndPassword(auth, email, password);
      if (auth.currentUser) {
        await updateProfile(auth.currentUser, { displayName: name });
      }
      await syncWithBackend(userCredential.user, name, role);
    } catch (err: any) {
      throw new Error(getFirebaseAuthErrorMessage(err));
    }
  };

  const resetPassword = async (email: string) => {
    try {
      await sendPasswordResetEmail(auth, email);
    } catch (err: any) {
      throw new Error(getFirebaseAuthErrorMessage(err));
    }
  };

  const logout = async () => {
    try {
      await signOut(auth);
    } catch (err) {
      console.warn('Firebase sign out error:', err);
    }
    setToken(null);
    setUser(null);
    setFirebaseUser(null);
    localStorage.removeItem('auth_token');
    localStorage.removeItem('auth_user');
    authApi.logout().catch(() => {});
  };

  return (
    <AuthContext.Provider value={{
      user,
      firebaseUser,
      token,
      isLoading,
      login,
      loginWithGoogle,
      register,
      resetPassword,
      logout,
      isAuthenticated: !!token && !!user,
      isAdmin: user?.role === 'ADMIN',
      isResearcher: user?.role === 'RESEARCHER' || user?.role === 'ADMIN',
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
