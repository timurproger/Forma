import buildApiUrl from '../../static/api-url.js';
import type { TokenResponse } from '../types/auth';

export interface TokenStorage {
  read(): Promise<string | null>;
  write(value: string): Promise<void>;
  remove(): Promise<void>;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number | null,
    message: string,
    public readonly fields: Record<string, string> = {},
    public readonly conflict?: 'recorded-results',
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

type RequestOptions = {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE';
  body?: object;
  authenticated?: boolean;
};

const sessionExpired = () => new ApiError(401, 'Сессия истекла. Войди снова.');
const errors: Record<number, string> = {
  401: 'Не удалось подтвердить авторизацию.',
  403: 'Доступ запрещён.',
  409: 'Запрос конфликтует с существующими данными.',
  422: 'Проверь данные в форме.',
  429: 'Слишком много запросов. Попробуй позже.',
};
const validationMessages: Record<string, string> = {
  username: 'Имя должно содержать от 3 до 50 символов.',
  email: 'Укажи корректный адрес электронной почты.',
  password: 'Проверь длину пароля.',
  role: 'Выбери роль.',
  level: 'Выбери уровень.',
};

function httpError(status: number, payload: unknown) {
  const fields: Record<string, string> = {};
  if (status === 422 && payload && typeof payload === 'object' && 'detail' in payload &&
      Array.isArray(payload.detail)) {
    for (const issue of payload.detail) {
      const field = issue && Array.isArray(issue.loc) ? issue.loc.at(-1) : null;
      if (typeof field === 'string' && Object.hasOwn(validationMessages, field)) {
        fields[field] = validationMessages[field];
      }
    }
  }
  const recordedResults = status === 409 && payload && typeof payload === 'object' && 'detail' in payload &&
    (payload.detail === 'Assignment has recorded results' || payload.detail === 'Workout exercise has recorded results');
  return new ApiError(status, errors[status] ?? 'Сервер не смог обработать запрос.', fields,
    recordedResults ? 'recorded-results' : undefined);
}

function parseTokens(value: unknown): TokenResponse {
  if (
    !value || typeof value !== 'object' ||
    !('access_token' in value) || typeof value.access_token !== 'string' ||
    !('refresh_token' in value) || typeof value.refresh_token !== 'string' ||
    !('token_type' in value) || value.token_type !== 'bearer' ||
    !value.access_token || !value.refresh_token
  ) {
    throw new ApiError(null, 'Сервер вернул некорректную сессию.');
  }
  return { access_token: value.access_token, refresh_token: value.refresh_token, token_type: 'bearer' };
}

export class ApiClient {
  private tokens: TokenResponse | null = null;
  private generation = 0;
  private refresh: Promise<TokenResponse> | null = null;
  private storageQueue: Promise<void> = Promise.resolve();
  private listeners = new Set<() => void>();

  constructor(
    private readonly baseUrl: string | undefined,
    private readonly storage: TokenStorage,
    private readonly transport: typeof fetch = (...args) => fetch(...args),
    private readonly timeoutMs = 10_000,
  ) {}

  subscribeToSessionEnd(listener: () => void) {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  }

  async restoreSession() {
    const generation = this.generation;
    await this.storageQueue;
    const saved = await this.storage.read();
    if (generation !== this.generation) return false;
    if (!saved) return false;
    try {
      this.tokens = parseTokens(JSON.parse(saved));
      return true;
    } catch {
      await this.endSession();
      return false;
    }
  }

  async startSession(value: TokenResponse) {
    const tokens = parseTokens(value);
    this.generation++;
    this.refresh = null;
    this.tokens = tokens;
    await this.queueStorage(() => this.storage.write(JSON.stringify(tokens)));
  }

  async endSession() {
    this.generation++;
    this.tokens = null;
    this.refresh = null;
    const removal = this.queueStorage(() => this.storage.remove());
    this.listeners.forEach((listener) => listener());
    await removal;
  }

  async request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    if (options.authenticated === false) return this.send<T>(path, options);

    const generation = this.generation;
    const original = this.tokens;
    if (!original) throw sessionExpired();
    try {
      const response = await this.send<T>(path, options, original.access_token);
      this.checkGeneration(generation);
      return response;
    } catch (error) {
      this.checkGeneration(generation);
      if (!(error instanceof ApiError) || error.status !== 401) throw error;
    }

    // Another request may already have refreshed the token while this 401 was in flight.
    const current = this.tokens;
    const replacement = current && current.access_token !== original.access_token
      ? current
      : await this.refreshSession(generation, original.refresh_token);
    try {
      const response = await this.send<T>(path, options, replacement.access_token);
      this.checkGeneration(generation);
      return response;
    } catch (error) {
      this.checkGeneration(generation);
      if (error instanceof ApiError && error.status === 401 &&
          this.tokens?.access_token === replacement.access_token) {
        await this.endSession();
        throw sessionExpired();
      }
      throw error;
    }
  }

  private checkGeneration(generation: number) {
    if (generation !== this.generation) throw sessionExpired();
  }

  private refreshSession(generation: number, refreshToken: string) {
    if (this.refresh) return this.refresh;
    const pending = this.rotate(generation, refreshToken).finally(() => {
      if (this.refresh === pending) this.refresh = null;
    });
    this.refresh = pending;
    return pending;
  }

  private async rotate(generation: number, refreshToken: string) {
    let next: TokenResponse;
    try {
      next = parseTokens(await this.send<unknown>('/auth/refresh', {
        method: 'POST', body: { refresh_token: refreshToken },
      }));
    } catch (error) {
      this.checkGeneration(generation);
      if (error instanceof ApiError && [401, 403, 422].includes(error.status ?? 0)) {
        await this.endSession();
        throw sessionExpired();
      }
      throw error;
    }
    this.checkGeneration(generation);
    this.tokens = next;
    await this.queueStorage(() => this.storage.write(JSON.stringify(next)));
    this.checkGeneration(generation);
    return next;
  }

  private queueStorage(operation: () => Promise<void>) {
    const result = this.storageQueue.then(operation);
    this.storageQueue = result.catch(() => undefined);
    return result;
  }

  private async send<T>(path: string, options: RequestOptions, accessToken?: string) {
    let base: URL;
    try {
      base = new URL(this.baseUrl?.trim() ?? '');
      if (
        !['http:', 'https:'].includes(base.protocol) || !base.hostname || base.username || base.password ||
        base.search || base.hash || base.pathname !== '/'
      ) throw new Error();
    } catch {
      throw new ApiError(null, 'Укажи адрес API в EXPO_PUBLIC_API_URL.');
    }
    let url: string;
    try {
      url = buildApiUrl(base.origin, path);
    } catch (error) {
      if (error instanceof TypeError) throw new ApiError(null, error.message);
      throw error;
    }
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), this.timeoutMs);
    try {
      const response = await this.transport(url, {
        method: options.method ?? 'GET',
        headers: {
          Accept: 'application/json',
          ...(options.body ? { 'Content-Type': 'application/json' } : {}),
          ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
        },
        body: options.body ? JSON.stringify(options.body) : undefined,
        signal: controller.signal,
        redirect: 'error',
        credentials: 'omit',
      });
      const payload: unknown = response.status === 204 ? undefined
        : await response.json().catch((error: unknown) => {
          if (controller.signal.aborted) throw error;
          if (!response.ok) return undefined;
          throw new ApiError(null, 'Сервер вернул некорректный ответ.');
        });
      if (!response.ok) throw httpError(response.status, payload);
      return payload as T;
    } catch (error) {
      if (error instanceof ApiError) throw error;
      throw new ApiError(null, controller.signal.aborted
        ? 'Сервер не ответил вовремя. Попробуй снова.'
        : 'Не удалось связаться с сервером. Проверь подключение.');
    } finally {
      clearTimeout(timeout);
    }
  }
}
