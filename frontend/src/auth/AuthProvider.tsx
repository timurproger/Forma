import { createContext, useCallback, useContext, useEffect, useRef, useState, type PropsWithChildren } from 'react';
import { ApiClient, ApiError } from '../api/client';
import type { Credentials, ProfileUpdate, Registration, TokenResponse, UserProfile } from '../types/auth';
import { tokenStorage } from './tokenStorage';

type AuthState =
  | { status: 'loading'; error?: string }
  | { status: 'authenticated'; user: UserProfile }
  | { status: 'unauthenticated'; notice?: string };

type AuthContextValue = AuthState & {
  api: ApiClient;
  retryRestore(): Promise<void>;
  register(data: Registration): Promise<void>;
  signIn(data: Credentials): Promise<void>;
  signOut(): Promise<void>;
  updateProfile(changes: ProfileUpdate): Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: PropsWithChildren) {
  const [api] = useState(() => new ApiClient(process.env.EXPO_PUBLIC_API_URL, tokenStorage));
  const [state, setState] = useState<AuthState>({ status: 'loading' });
  const operation = useRef(0);

  const retryRestore = useCallback(async () => {
    const current = ++operation.current;
    setState({ status: 'loading' });
    try {
      const restored = await api.restoreSession();
      if (current !== operation.current) return;
      if (!restored) {
        setState({ status: 'unauthenticated' });
        return;
      }
      const user = await api.request<UserProfile>('/users/me');
      if (current === operation.current) setState({ status: 'authenticated', user });
    } catch (error) {
      if (current === operation.current) {
        setState({
          status: 'loading',
          error: error instanceof ApiError ? error.message : 'Не удалось прочитать сохранённую сессию.',
        });
      }
    }
  }, [api]);

  useEffect(() => {
    const unsubscribe = api.subscribeToSessionEnd(() => {
      operation.current++;
      setState({ status: 'unauthenticated' });
    });
    void retryRestore();
    return () => {
      operation.current++;
      unsubscribe();
    };
  }, [api, retryRestore]);

  async function register(data: Registration) {
    await api.request<UserProfile>('/auth/register', {
      method: 'POST', authenticated: false, body: data,
    });
  }

  async function signIn(data: Credentials) {
    const current = ++operation.current;
    const tokens = await api.request<TokenResponse>('/auth/login', {
      method: 'POST', authenticated: false, body: data,
    });
    if (current !== operation.current) return;
    try {
      await api.startSession(tokens);
      const user = await api.request<UserProfile>('/users/me');
      if (current === operation.current) setState({ status: 'authenticated', user });
    } catch (error) {
      if (current === operation.current) await api.endSession().catch(() => undefined);
      throw error;
    }
  }

  async function signOut() {
    try {
      await api.endSession();
    } catch {
      setState({
        status: 'unauthenticated',
        notice: 'Хранилище недоступно. Удаление сохранённой сессии не подтверждено.',
      });
    }
  }

  async function updateProfile(changes: ProfileUpdate) {
    const current = operation.current;
    const user = await api.request<UserProfile>('/users/me', { method: 'PATCH', body: changes });
    if (current === operation.current) setState({ status: 'authenticated', user });
  }

  return (
    <AuthContext.Provider value={{ ...state, api, retryRestore, register, signIn, signOut, updateProfile }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error('AuthProvider is required');
  return auth;
}
