import { useFocusEffect } from 'expo-router';
import { useCallback, useMemo, useRef, useState } from 'react';
import { ApiError } from '../api/client';
import { workoutApi } from '../api/workouts';
import { useAuth } from '../auth/AuthProvider';

export function useWorkoutApi() {
  const { api } = useAuth();
  return useMemo(() => workoutApi(api), [api]);
}

export function errorMessage(error: unknown) {
  if (error instanceof ApiError && error.status === 404) return 'Запись не найдена или уже удалена.';
  return error instanceof Error ? error.message : 'Не удалось выполнить запрос. Попробуй ещё раз.';
}

export function useResource<T>(load: () => Promise<T>) {
  const [data, setData] = useState<{ load: typeof load; value: T }>();
  const [error, setError] = useState<{ load: typeof load; message: string }>();
  const [loading, setLoading] = useState(true);
  const ticket = useRef(0);

  const reload = useCallback(async () => {
    const request = ++ticket.current;
    setLoading(true);
    setError(undefined);
    try {
      const value = await load();
      if (request === ticket.current) setData({ load, value });
    } catch (failure) {
      if (request === ticket.current) setError({ load, message: errorMessage(failure) });
    } finally {
      if (request === ticket.current) setLoading(false);
    }
  }, [load]);

  useFocusEffect(useCallback(() => {
    void reload();
    return () => { ticket.current++; };
  }, [reload]));

  const currentData = data?.load === load ? data.value : undefined;
  const currentError = error?.load === load ? error.message : undefined;
  return { data: currentData, error: currentError, loading: loading || (!currentError && currentData === undefined), reload };
}

export function useMutation() {
  const lock = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function run(action: () => Promise<unknown>) {
    if (lock.current) return false;
    lock.current = true;
    setError(undefined);
    setBusy(true);
    try {
      await action();
      return true;
    } catch (failure) {
      setError(errorMessage(failure));
      return false;
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return { busy, error, run };
}
