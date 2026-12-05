import assert from 'node:assert/strict';
import test from 'node:test';
import { ApiClient, ApiError, type TokenStorage } from '../src/api/client.ts';
import { validateRegistration } from '../src/auth/validation.ts';
import type { TokenResponse } from '../src/types/auth.ts';

const original: TokenResponse = { access_token: 'old', refresh_token: 'refresh-old', token_type: 'bearer' };
const updated: TokenResponse = { access_token: 'new', refresh_token: 'refresh-new', token_type: 'bearer' };
const profile = { id: 'test', username: 'Student', email: 'student@example.com', role: 'student', level: 'beginner' };
const json = (body: object, status = 200) => Response.json(body, { status });
const rejected = () => json({ detail: 'Invalid or missing token' }, 401);

function memoryStorage(initial: string | null = null) {
  let saved = initial;
  const adapter: TokenStorage = {
    read: async () => saved,
    write: async (value) => { saved = value; },
    remove: async () => { saved = null; },
  };
  return adapter;
}

function deferred() {
  let resolve!: () => void;
  const promise = new Promise<void>((complete) => { resolve = complete; });
  return { promise, resolve };
}

test('register uses the FastAPI contract and does not create a session', async () => {
  const store = memoryStorage();
  const api = new ApiClient('http://127.0.0.1:8000', store, async (url, init) => {
    assert.equal(url, 'http://127.0.0.1:8000/api/v1/auth/register');
    assert.equal(new Headers(init?.headers).get('Authorization'), null);
    assert.deepEqual(JSON.parse(String(init?.body)), {
      username: 'Student', email: 'student@example.com', password: 'valid-password',
      role: 'student', level: 'beginner',
    });
    return json(profile, 201);
  });
  const result = await api.request('/auth/register', {
    authenticated: false, method: 'POST',
    body: {
      username: 'Student', email: 'student@example.com', password: 'valid-password',
      role: 'student', level: 'beginner',
    },
  });
  assert.deepEqual(result, profile);
  assert.equal(await store.read(), null);
  await assert.rejects(api.request('/users/me'), { status: 401 });
});

test('login stores the JWT pair, restore reads it and PATCH uses the bearer token', async () => {
  const store = memoryStorage();
  const transport: typeof fetch = async (url, init) => {
    if (String(url).endsWith('/auth/login')) {
      assert.equal(new Headers(init?.headers).has('Authorization'), false);
      const credentials = JSON.parse(String(init?.body));
      return credentials.password === 'correct-password' ? json(original) : rejected();
    }
    assert.equal(new Headers(init?.headers).get('Authorization'), 'Bearer old');
    if (init?.method === 'PATCH') {
      assert.deepEqual(JSON.parse(String(init.body)), { username: 'Updated', level: 'advanced' });
      return json({ ...profile, username: 'Updated', level: 'advanced' });
    }
    return json(profile);
  };
  const api = new ApiClient('http://localhost:8000', store, transport);
  const credentials = { email: profile.email, password: 'wrong-password' };
  const login = { authenticated: false, method: 'POST' } as const;
  await assert.rejects(api.request('/auth/login', { ...login, body: credentials }), { status: 401 });
  const tokens = await api.request<TokenResponse>('/auth/login', {
    ...login, body: { ...credentials, password: 'correct-password' },
  });
  await api.startSession(tokens);
  assert.deepEqual(JSON.parse((await store.read())!), original);

  const relaunched = new ApiClient('http://localhost:8000', store, transport);
  assert.equal(await relaunched.restoreSession(), true);
  assert.deepEqual(await relaunched.request('/users/me'), profile);
  assert.deepEqual(await relaunched.request('/users/me', {
    method: 'PATCH', body: { username: 'Updated', level: 'advanced' },
  }), { ...profile, username: 'Updated', level: 'advanced' });

  await relaunched.endSession();
  assert.equal(await store.read(), null);
  await assert.rejects(relaunched.request('/users/me'), { status: 401 });
});

test('parallel expired requests share refresh and late 401 uses the updated token', async () => {
  const store = memoryStorage(JSON.stringify(original));
  const refreshStarted = deferred();
  const allowRefresh = deferred();
  const allowLate = deferred();
  const earlyPairStarted = deferred();
  let refreshes = 0;
  let earlyRequests = 0;
  const tokensUsed: string[] = [];
  const api = new ApiClient('http://localhost:8000', store, async (url, init) => {
    if (String(url).endsWith('/auth/refresh')) {
      refreshes++;
      assert.deepEqual(JSON.parse(String(init?.body)), { refresh_token: 'refresh-old' });
      refreshStarted.resolve();
      await allowRefresh.promise;
      return json(updated);
    }
    const token = new Headers(init?.headers).get('Authorization')!;
    tokensUsed.push(token);
    if (token === 'Bearer old') {
      if (String(url).endsWith('/late')) await allowLate.promise;
      else if (++earlyRequests === 2) earlyPairStarted.resolve();
      return rejected();
    }
    return json(profile);
  });
  await api.restoreSession();
  const first = api.request('/users/me');
  const second = api.request('/users/me');
  const late = api.request('/late');
  await Promise.all([refreshStarted.promise, earlyPairStarted.promise]);
  allowRefresh.resolve();
  await Promise.all([first, second]);
  allowLate.resolve();
  await late;
  assert.equal(refreshes, 1);
  assert.deepEqual(tokensUsed, ['Bearer old', 'Bearer old', 'Bearer old', 'Bearer new', 'Bearer new', 'Bearer new']);
  assert.deepEqual(JSON.parse((await store.read())!), updated);
});

test('an invalid refresh clears the session and notifies the route guard', async () => {
  const store = memoryStorage(JSON.stringify(original));
  let ended = 0;
  const api = new ApiClient('http://localhost:8000', store, async () => rejected());
  api.subscribeToSessionEnd(() => { ended++; });
  await api.restoreSession();
  await assert.rejects(api.request('/users/me'), { status: 401 });
  assert.equal(ended, 1);
  assert.equal(await store.read(), null);
});

test('a second 401 ends the session without a second refresh or retry', async () => {
  const calls: string[] = [];
  const store = memoryStorage();
  const api = new ApiClient('http://localhost:8000', store, async (url) => {
    calls.push(new URL(String(url)).pathname);
    return String(url).endsWith('/auth/refresh') ? json(updated) : rejected();
  });
  await api.startSession(original);
  await assert.rejects(api.request('/users/me'), { status: 401 });
  assert.deepEqual(calls, ['/api/v1/users/me', '/api/v1/auth/refresh', '/api/v1/users/me']);
  assert.equal(await store.read(), null);
});

test('logout while refresh is pending cannot persist a replacement session', async () => {
  const store = memoryStorage(JSON.stringify(original));
  const refreshStarted = deferred();
  const allowRefresh = deferred();
  const api = new ApiClient('http://localhost:8000', store, async (url) => {
    if (!String(url).endsWith('/auth/refresh')) return rejected();
    refreshStarted.resolve();
    await allowRefresh.promise;
    return json(updated);
  });
  await api.restoreSession();
  const request = api.request('/users/me');
  await refreshStarted.promise;
  await api.endSession();
  allowRefresh.resolve();
  await assert.rejects(request, { status: 401 });
  assert.equal(await store.read(), null);
});

test('transient refresh network failure keeps the stored session for retry', async () => {
  const store = memoryStorage(JSON.stringify(original));
  const api = new ApiClient('http://localhost:8000', store, async (url) => {
    if (String(url).endsWith('/auth/refresh')) throw new Error('offline');
    return rejected();
  });
  assert.equal(await api.restoreSession(), true);
  await assert.rejects(api.request('/users/me'), /Не удалось связаться/);
  assert.deepEqual(JSON.parse((await store.read())!), original);
});

test('times out a pending request and reports sanitized FastAPI validation', async () => {
  const api = new ApiClient('http://localhost:8000', memoryStorage(), async (_url, init) => {
    return await new Promise<Response>((_resolve, reject) => {
      init?.signal?.addEventListener('abort', () => reject(new Error('aborted')), { once: true });
    });
  }, 15);
  await assert.rejects(api.request('/auth/login', { authenticated: false }), /не ответил вовремя/);

  const validating = new ApiClient('http://localhost:8000', memoryStorage(), async () =>
    json({ detail: [{ loc: ['body', 'password'], input: 'secret', msg: 'raw secret' }] }, 422));
  await assert.rejects(validating.request('/auth/register', { authenticated: false }), (error) =>
    error instanceof ApiError && error.status === 422 && error.fields.password.length > 0 &&
    !JSON.stringify(error).includes('secret'));
});

test('registration validates name, email, password length and confirmation', () => {
  const fields = validateRegistration({
    username: ' ', email: 'bad', password: 'short', role: 'student', level: 'beginner',
  }, 'other');
  assert.deepEqual(Object.keys(fields), ['username', 'email', 'password', 'confirmation']);
});

test('Web persists credentials only in the local development tab', async () => {
  const { tokenStorage } = await import('../src/auth/tokenStorage.web.ts');
  const data = new Map<string, string>();
  const fakeWindow = {
    location: { hostname: 'localhost' },
    sessionStorage: {
      getItem: (key: string) => data.get(key) ?? null,
      setItem: (key: string, value: string) => { data.set(key, value); },
      removeItem: (key: string) => { data.delete(key); },
    },
  };
  Object.defineProperty(globalThis, 'window', { value: fakeWindow, configurable: true });
  try {
    await tokenStorage.write('local-test-tokens');
    assert.equal(data.size, 1);
    await tokenStorage.remove();
    assert.equal(data.size, 0);
    fakeWindow.location.hostname = 'preview.example.com';
    await tokenStorage.write('memory-only-test-tokens');
    assert.equal(data.size, 0);
    assert.equal(await tokenStorage.read(), 'memory-only-test-tokens');
    await tokenStorage.remove();
    assert.equal(await tokenStorage.read(), null);
  } finally {
    Reflect.deleteProperty(globalThis, 'window');
  }
});
