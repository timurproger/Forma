import type { TokenStorage } from '../api/client';

const key = 'forma.session.v1';
let memory: string | null = null;

function storageForLocalTab() {
  if (typeof window === 'undefined' || !['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)) {
    return null;
  }
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

export const tokenStorage: TokenStorage = {
  async read() {
    return storageForLocalTab()?.getItem(key) ?? memory;
  },
  async write(value) {
    storageForLocalTab()?.setItem(key, value);
    memory = value;
  },
  async remove() {
    memory = null;
    storageForLocalTab()?.removeItem(key);
  },
};
