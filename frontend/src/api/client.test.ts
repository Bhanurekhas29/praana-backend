// Run with:  npm test      (Node's built-in test runner, no extra packages)
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { ApiError, createApiClient, errorFrom } from './client.ts';

// ---------------------------------------------------------------- helpers
function memoryStore(start: { access: string; refresh: string } | null) {
  let tokens = start;
  const calls = { cleared: 0 };
  return {
    calls,
    get: async () => tokens,
    set: async (t: { access: string; refresh: string }) => {
      tokens = t;
    },
    clear: async () => {
      tokens = null;
      calls.cleared++;
    },
    peek: () => tokens,
  };
}

type Reply = { status: number; body?: unknown } | Error;

/** A fake server: answers from a list, and remembers every request it was sent. */
function fakeFetch(handler: (url: string, init: RequestInit, n: number) => Reply) {
  const seen: { url: string; method: string; auth: string | null; body: unknown }[] = [];
  const impl = (async (url: string, init: RequestInit = {}) => {
    const headers = (init.headers ?? {}) as Record<string, string>;
    seen.push({ url, method: String(init.method), auth: headers.Authorization ?? null, body: init.body ? JSON.parse(String(init.body)) : undefined });
    const reply = handler(url, init, seen.length);
    if (reply instanceof Error) throw reply;
    const text = reply.body === undefined ? '' : JSON.stringify(reply.body);
    return { ok: reply.status >= 200 && reply.status < 300, status: reply.status, text: async () => text } as Response;
  }) as unknown as typeof fetch;
  return { impl, seen };
}

const BASE = 'http://api.test/api/v1';

// ---------------------------------------------------------------- requests
test('sends the login token and parses the answer', async () => {
  const server = fakeFetch(() => ({ status: 200, body: { name: 'Priya' } }));
  const api = createApiClient({ baseUrl: BASE, store: memoryStore({ access: 'A1', refresh: 'R1' }), fetchImpl: server.impl });
  assert.deepEqual(await api.get('/me/'), { name: 'Priya' });
  assert.equal(server.seen[0].url, `${BASE}/me/`);
  assert.equal(server.seen[0].auth, 'Bearer A1');
});

test('calls that need no login send no token', async () => {
  const server = fakeFetch(() => ({ status: 200, body: {} }));
  const api = createApiClient({ baseUrl: BASE, store: memoryStore({ access: 'A1', refresh: 'R1' }), fetchImpl: server.impl });
  await api.post('/auth/login/', { email: 'a@b.c' }, { auth: false });
  assert.equal(server.seen[0].auth, null);
});

test('query values are encoded and empty ones are left out', async () => {
  const server = fakeFetch(() => ({ status: 200, body: {} }));
  const api = createApiClient({ baseUrl: BASE, store: memoryStore(null), fetchImpl: server.impl });
  await api.get('/asanas/', { auth: false, query: { q: 'tree & balance', category: undefined, limit: 5 } });
  assert.equal(server.seen[0].url, `${BASE}/asanas/?q=tree%20%26%20balance&limit=5`);
});

test('an empty 204 answer is fine', async () => {
  const server = fakeFetch(() => ({ status: 204 }));
  const api = createApiClient({ baseUrl: BASE, store: memoryStore({ access: 'A', refresh: 'R' }), fetchImpl: server.impl });
  assert.equal(await api.delete('/me/favorites/video/1/'), null);
});

// ---------------------------------------------------------------- errors
test('Django errors become readable messages', () => {
  assert.equal(errorFrom(400, { email: ['An account with this email already exists.'] }).message, 'An account with this email already exists.');
  assert.deepEqual(errorFrom(400, { password: ['Too short.', 'Too common.'] }).fields, { password: ['Too short.', 'Too common.'] });
  assert.equal(errorFrom(403, { error: 'pro_required', message: 'Upgrade to Pro to open this item.' }).message, 'Upgrade to Pro to open this item.');
  assert.equal(errorFrom(403, { error: 'pro_required', message: 'x' }).code, 'pro_required');
  assert.equal(errorFrom(429, { detail: 'Request was throttled.' }).message, 'Request was throttled.');
  assert.match(errorFrom(500, null).message, /try again/i);
  assert.match(errorFrom(404, null).message, /404/);
});

test('a server that cannot be reached gives a friendly network error', async () => {
  const server = fakeFetch(() => new TypeError('Network request failed'));
  const api = createApiClient({ baseUrl: BASE, store: memoryStore(null), fetchImpl: server.impl });
  await assert.rejects(api.get('/home/', { auth: false }), (e: ApiError) => e.status === 0 && e.code === 'network' && /internet/i.test(e.message));
});

test('a request that takes too long is cancelled', async () => {
  const slow = ((_: string, init: RequestInit) =>
    new Promise((_resolve, reject) => init.signal?.addEventListener('abort', () => reject(new Error('aborted'))))) as unknown as typeof fetch;
  const api = createApiClient({ baseUrl: BASE, store: memoryStore(null), fetchImpl: slow, timeoutMs: 30 });
  await assert.rejects(api.get('/home/', { auth: false }), (e: ApiError) => e.code === 'network');
});

// ---------------------------------------------------------------- expired login
test('an expired token is renewed and the request is repeated', async () => {
  const store = memoryStore({ access: 'OLD', refresh: 'R1' });
  const server = fakeFetch((url, _init, n) => {
    if (url.endsWith('/auth/refresh/')) return { status: 200, body: { access: 'NEW', refresh: 'R2' } };
    return n === 1 ? { status: 401, body: { detail: 'Token expired' } } : { status: 200, body: { ok: true } };
  });
  const api = createApiClient({ baseUrl: BASE, store, fetchImpl: server.impl });
  assert.deepEqual(await api.get('/home/'), { ok: true });
  assert.deepEqual(
    server.seen.map((s) => [s.method, s.url.replace(BASE, ''), s.auth]),
    [['GET', '/home/', 'Bearer OLD'], ['POST', '/auth/refresh/', null], ['GET', '/home/', 'Bearer NEW']],
  );
  assert.deepEqual(server.seen[1].body, { refresh: 'R1' });
  assert.deepEqual(store.peek(), { access: 'NEW', refresh: 'R2' }); // the rotated refresh token is saved
});

test('several requests that expire together share one refresh', async () => {
  const store = memoryStore({ access: 'OLD', refresh: 'R1' });
  let refreshes = 0;
  const server = fakeFetch((url, init) => {
    if (url.endsWith('/auth/refresh/')) {
      refreshes++;
      return { status: 200, body: { access: 'NEW', refresh: 'R2' } };
    }
    const auth = (init.headers as Record<string, string>).Authorization;
    return auth === 'Bearer NEW' ? { status: 200, body: { ok: true } } : { status: 401, body: {} };
  });
  const api = createApiClient({ baseUrl: BASE, store, fetchImpl: server.impl });
  const results = await Promise.all([api.get('/home/'), api.get('/me/'), api.get('/me/stats/')]);
  assert.equal(refreshes, 1, 'refreshed more than once');
  assert.deepEqual(results, [{ ok: true }, { ok: true }, { ok: true }]);
});

test('when the refresh token is also dead the member is signed out', async () => {
  const store = memoryStore({ access: 'OLD', refresh: 'DEAD' });
  let signedOut = 0;
  const server = fakeFetch((url) => (url.endsWith('/auth/refresh/') ? { status: 401, body: { detail: 'Token is blacklisted' } } : { status: 401, body: {} }));
  const api = createApiClient({ baseUrl: BASE, store, fetchImpl: server.impl, onSignedOut: () => signedOut++ });
  await assert.rejects(api.get('/home/'), (e: ApiError) => e.status === 401);
  assert.equal(store.peek(), null);
  assert.equal(signedOut, 1);
});

test('a network problem during refresh does NOT sign the member out', async () => {
  const store = memoryStore({ access: 'OLD', refresh: 'R1' });
  let signedOut = 0;
  const server = fakeFetch((url) => (url.endsWith('/auth/refresh/') ? new TypeError('offline') : { status: 401, body: {} }));
  const api = createApiClient({ baseUrl: BASE, store, fetchImpl: server.impl, onSignedOut: () => signedOut++ });
  await assert.rejects(api.get('/home/'), (e: ApiError) => e.code === 'network');
  assert.deepEqual(store.peek(), { access: 'OLD', refresh: 'R1' }); // still signed in, will work when the signal returns
  assert.equal(signedOut, 0);
});

test('a wrong password on login is a plain 401: no refresh attempt, no sign-out', async () => {
  const store = memoryStore({ access: 'A', refresh: 'R' });
  let signedOut = 0;
  const server = fakeFetch(() => ({ status: 401, body: { detail: 'No active account' } }));
  const api = createApiClient({ baseUrl: BASE, store, fetchImpl: server.impl, onSignedOut: () => signedOut++ });
  await assert.rejects(api.post('/auth/login/', { email: 'x', password: 'y' }, { auth: false }), (e: ApiError) => e.status === 401);
  assert.equal(server.seen.length, 1);
  assert.equal(signedOut, 0);
  assert.notEqual(store.peek(), null);
});

test('other errors (403, 404, 500) are not treated as an expired login', async () => {
  for (const status of [403, 404, 500]) {
    const server = fakeFetch(() => ({ status, body: {} }));
    const api = createApiClient({ baseUrl: BASE, store: memoryStore({ access: 'A', refresh: 'R' }), fetchImpl: server.impl });
    await assert.rejects(api.get('/home/'), (e: ApiError) => e.status === status);
    assert.equal(server.seen.length, 1, `status ${status} caused extra requests`);
  }
});

test('if another request already renewed the token, this one just retries with it', async () => {
  const store = memoryStore({ access: 'OLD', refresh: 'R1' });
  const server = fakeFetch((url, init) => {
    if (url.endsWith('/auth/refresh/')) return { status: 500, body: {} }; // must not be called
    const auth = (init.headers as Record<string, string>).Authorization;
    if (auth === 'Bearer OLD') {
      void store.set({ access: 'NEWER', refresh: 'R2' }); // someone else renewed meanwhile
      return { status: 401, body: {} };
    }
    return { status: 200, body: { ok: true } };
  });
  const api = createApiClient({ baseUrl: BASE, store, fetchImpl: server.impl });
  assert.deepEqual(await api.get('/home/'), { ok: true });
  assert.ok(!server.seen.some((s) => s.url.endsWith('/auth/refresh/')));
});
