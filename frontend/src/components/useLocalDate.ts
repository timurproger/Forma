import { useEffect, useState } from 'react';
import { AppState } from 'react-native';

export function useLocalDate() {
  const [date, setDate] = useState<Date | null>(null);
  useEffect(() => {
    const refresh = () => setDate(new Date());
    refresh();
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') refresh();
    });
    return () => subscription.remove();
  }, []);
  return date;
}
