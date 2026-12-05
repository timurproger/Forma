import * as SecureStore from 'expo-secure-store';
import type { TokenStorage } from '../api/client';

const key = 'forma.session.v1';

export const tokenStorage: TokenStorage = {
  read: () => SecureStore.getItemAsync(key),
  write: (value) => SecureStore.setItemAsync(key, value),
  remove: () => SecureStore.deleteItemAsync(key),
};
