import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

import type { TokenStore } from './client';
import type { Tokens } from './types';

const KEY = 'praana.tokens';

// On a phone the tokens go in the secure store (Keychain / Keystore). On the web there is no secure store,
// so the browser's localStorage is used instead (this is only for testing in a browser).
const onWeb = Platform.OS === 'web';

async function read(): Promise<string | null> {
  if (onWeb) return typeof localStorage === 'undefined' ? null : localStorage.getItem(KEY);
  return SecureStore.getItemAsync(KEY);
}

async function write(value: string): Promise<void> {
  if (onWeb) {
    if (typeof localStorage !== 'undefined') localStorage.setItem(KEY, value);
    return;
  }
  await SecureStore.setItemAsync(KEY, value);
}

async function remove(): Promise<void> {
  if (onWeb) {
    if (typeof localStorage !== 'undefined') localStorage.removeItem(KEY);
    return;
  }
  await SecureStore.deleteItemAsync(KEY);
}

export const tokenStore: TokenStore = {
  async get(): Promise<Tokens | null> {
    try {
      const raw = await read();
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      return typeof parsed?.access === 'string' && typeof parsed?.refresh === 'string' ? parsed : null;
    } catch {
      return null; // unreadable or missing: treat as signed out
    }
  },
  async set(tokens) {
    await write(JSON.stringify(tokens));
  },
  async clear() {
    try {
      await remove();
    } catch {
      /* nothing to remove */
    }
  },
};
