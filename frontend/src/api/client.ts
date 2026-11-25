/**
 * The one place that talks to the Django API.
 *
 *  - adds the login token to every request
 *  - when the token has expired (401), gets a new one with the refresh token and tries once more
 *  - turns every failure into an ApiError with a message that is safe to show to the member
 *
 * It has no React or Expo imports, so it can be tested on its own (client.test.ts).
 */
import type { Tokens } from './types';

export interface TokenStore {
  get(): Promise<Tokens | null>;
  set(tokens: Tokens): Promise<void>;
  clear(): Promise<void>;
}

export class ApiError extends Error {
  status: number; // 0 means the server could not be reached
  code?: string; // for example "pro_required", "already_subscribed", "network"
  fields: Record<string, string[]>; // field-by-field messages for forms
  body: unknown;

  constructor(status: number, message: string, extra: { code?: string; fields?: Record<string, string[]>; body?: unknown } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = extra.code;
    this.fields = extra.fields ?? {};
    this.body = extra.body;
  }
}

export interface RequestOptions {
  body?: unknown;
  query?: Record<string, string | number | undefined>;
  /** false for calls that need no login (login, register, forgot password ...) */
  auth?: boolean;
}

export interface ClientOptions {
  baseUrl: string;
  store: TokenStore;
  fetchImpl?: typeof fetch;
  /** called when the session can no longer be renewed, so the app can go back to the Welcome screen */
  onSignedOut?: () => void;
  timeoutMs?: number;
}

type Json = Record<string, unknown>;

function asText(value: unknown): string | undefined {
  if (typeof value === 'string' && value.trim()) return value;
  if (Array.isArray(value) && typeof value[0] === 'string') return value[0];
  return undefined;
}

/** Django REST Framework answers errors as {detail}, {error, message}, or {field: ["..."]}. */
export function errorFrom(status: number, body: unknown): ApiError {
  const data: Json = body && typeof body === 'object' && !Array.isArray(body) ? (body as Json) : {};
  const fields: Record<string, string[]> = {};
  for (const [key, value] of Object.entries(data)) {
    if (key === 'detail' || key === 'error' || key === 'message') continue;
    const list = Array.isArray(value) ? value.filter((v): v is string => typeof v === 'string') : typeof value === 'string' ? [value] : [];
    if (list.length) fields[key] = list;
  }
  const firstField = Object.values(fields)[0]?.[0];
  const message =
    asText(data.message) ?? asText(data.detail) ?? firstField ?? (status >= 500 ? 'Something went wrong on our side. Please try again.' : `Request failed (${status}).`);
  return new ApiError(status, message, { code: typeof data.error === 'string' ? data.error : undefined, fields, body });
}

export function createApiClient(opts: ClientOptions) {
  const { baseUrl, store, timeoutMs = 20000 } = opts;
  const doFetch: typeof fetch = opts.fetchImpl ?? ((...args) => fetch(...args));
  let refreshing: Promise<Tokens | null> | null = null;

  async function send<T>(method: string, path: string, o: RequestOptions & { token?: string } = {}): Promise<T> {
    let url = `${baseUrl}${path}`;
    if (o.query) {
      const pairs = Object.entries(o.query).filter(([, v]) => v !== undefined && v !== '');
      if (pairs.length) url += `?${pairs.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`).join('&')}`;
    }
    const headers: Record<string, string> = { Accept: 'application/json' };
    if (o.body !== undefined) headers['Content-Type'] = 'application/json';
    if (o.token) headers.Authorization = `Bearer ${o.token}`;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    let response: Response;
    try {
      response = await doFetch(url, { method, headers, body: o.body !== undefined ? JSON.stringify(o.body) : undefined, signal: controller.signal });
    } catch {
      throw new ApiError(0, "Can't reach the server. Please check your internet connection and try again.", { code: 'network' });
    } finally {
      clearTimeout(timer);
    }

    const text = await response.text();
    let data: unknown = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = null;
      }
    }
    if (!response.ok) throw errorFrom(response.status, data);
    return data as T;
  }

  /** One refresh at a time: if five requests expire together, they all wait for the same new token. */
  function refreshTokens(): Promise<Tokens | null> {
    if (!refreshing) {
      refreshing = (async () => {
        const current = await store.get();
        if (!current) return null;
        try {
          const res = await send<{ access: string; refresh?: string }>('POST', '/auth/refresh/', { body: { refresh: current.refresh } });
          const next = { access: res.access, refresh: res.refresh ?? current.refresh };
          await store.set(next);
          return next;
        } catch (e) {
          if (e instanceof ApiError && [400, 401, 403].includes(e.status)) {
            await store.clear(); // the refresh token is no good any more: the member must sign in again
            opts.onSignedOut?.();
            return null;
          }
          throw e; // a network problem must not sign the member out
        }
      })().finally(() => {
        refreshing = null;
      });
    }
    return refreshing;
  }

  async function request<T>(method: string, path: string, o: RequestOptions = {}): Promise<T> {
    const needsLogin = o.auth !== false;
    const tokens = needsLogin ? await store.get() : null;
    try {
      return await send<T>(method, path, { ...o, token: tokens?.access });
    } catch (e) {
      if (!(needsLogin && tokens && e instanceof ApiError && e.status === 401)) throw e;
      // Another request may already have renewed the token while this one was in flight.
      const latest = await store.get();
      const fresh = latest && latest.access !== tokens.access ? latest : await refreshTokens();
      if (!fresh) throw e;
      return send<T>(method, path, { ...o, token: fresh.access });
    }
  }

  return {
    get: <T>(path: string, o?: RequestOptions) => request<T>('GET', path, o),
    post: <T>(path: string, body?: unknown, o?: RequestOptions) => request<T>('POST', path, { ...o, body: body ?? {} }),
    put: <T>(path: string, body?: unknown, o?: RequestOptions) => request<T>('PUT', path, { ...o, body: body ?? {} }),
    patch: <T>(path: string, body?: unknown, o?: RequestOptions) => request<T>('PATCH', path, { ...o, body: body ?? {} }),
    delete: <T>(path: string, o?: RequestOptions) => request<T>('DELETE', path, o),
    store,
  };
}

export type ApiClient = ReturnType<typeof createApiClient>;
