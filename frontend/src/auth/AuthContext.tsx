import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

import { api, ApiError, setSignedOutHandler, tokenStore, type User } from '@/api';

type Status = 'loading' | 'signedOut' | 'signedIn' | 'offline';

interface AuthValue {
  status: Status;
  user: User | null;
  signIn(email: string, password: string): Promise<void>;
  signUp(input: { name: string; email: string; password: string }): Promise<void>;
  signOut(): Promise<void>;
  refreshUser(): Promise<void>;
  /** Use a user the API just returned (for example after starting a plan). */
  setMember(user: User): void;
  retry(): void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<Status>('loading');
  const [user, setUser] = useState<User | null>(null);

  // On app start: if a saved login exists, check it by loading the profile.
  const boot = useCallback(async () => {
    setStatus('loading');
    const tokens = await tokenStore.get();
    if (!tokens) {
      setStatus('signedOut');
      return;
    }
    try {
      setUser(await api.me());
      setStatus('signedIn');
    } catch (e) {
      if (e instanceof ApiError && e.code === 'network') {
        setStatus('offline'); // keep the login, just ask the member to try again
      } else {
        await tokenStore.clear();
        setStatus('signedOut');
      }
    }
  }, []);

  useEffect(() => {
    setSignedOutHandler(() => {
      setUser(null);
      setStatus('signedOut');
    });
    boot();
    return () => setSignedOutHandler(null);
  }, [boot]);

  const value = useMemo<AuthValue>(
    () => ({
      status,
      user,
      async signIn(email, password) {
        const res = await api.login(email, password);
        setUser(res.user);
        setStatus('signedIn');
      },
      async signUp(input) {
        const res = await api.register(input);
        setUser(res.user);
        setStatus('signedIn');
      },
      async signOut() {
        try {
          await api.logout(); // cancels the refresh token on the server
        } catch {
          /* even if the server cannot be reached, sign out on this phone */
        }
        await tokenStore.clear();
        setUser(null);
        setStatus('signedOut');
      },
      async refreshUser() {
        setUser(await api.me());
      },
      setMember: (u: User) => setUser(u),
      retry: boot,
    }),
    [status, user, boot],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
