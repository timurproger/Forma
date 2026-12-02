import { useSyncExternalStore } from 'react';
import { Dimensions } from 'react-native';

function subscribe(onChange: () => void) {
  const subscription = Dimensions.addEventListener('change', onChange);
  return () => subscription.remove();
}

// Static web pages have no viewport until React hydrates in the browser.
export function useViewportWidth() {
  return useSyncExternalStore(subscribe, () => Dimensions.get('window').width, () => 0);
}
