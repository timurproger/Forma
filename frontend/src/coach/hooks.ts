import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { coachApi, type Invitation } from '../api/coach';
import { ApiError } from '../api/client';
import { connectedStudent } from '../api/workoutPlanning';
import { useAuth } from '../auth/AuthProvider';
import { useMutation, useResource, useWorkoutApi } from '../workouts/hooks';
import { createInvitationResponder } from './actions';

function useCoachApi() {
  const { api } = useAuth();
  return useMemo(() => coachApi(api), [api]);
}

export function useStudentCoach() {
  const client = useCoachApi();
  const invitations = useResource(client.pendingInvitations);
  const trainers = useResource(client.trainers);
  const [confirmed, setConfirmed] = useState<Set<string>>(() => new Set());
  const [status, setStatus] = useState<Record<string, { busy?: boolean; error?: string }>>({});
  const [notice, setNotice] = useState<string>();

  const reloadInvitations = invitations.reload;
  const reloadTrainers = trainers.reload;
  const respond = useMemo(() => createInvitationResponder({
    respond: client.respond,
    reloadInvitations,
    reloadTrainers,
    onConfirmed(id, action) {
      setConfirmed(previous => new Set(previous).add(id));
      setNotice(action === 'accept' ? 'Приглашение принято.' : 'Приглашение отклонено.');
    },
    onState(id, state) {
      setStatus(previous => ({ ...previous, [id]: state }));
      if (state.busy) setNotice(undefined);
    },
  }), [client, reloadInvitations, reloadTrainers]);

  return {
    trainers,
    invitations: { ...invitations, data: invitations.data?.filter(item => !confirmed.has(item.id)) },
    status,
    notice,
    respond,
  };
}

export function usePublicProfile(username?: string) {
  const client = useCoachApi();
  const load = useCallback(async () => {
    if (!username) return null;
    try {
      return await client.profile(username);
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }
  }, [client, username]);
  return useResource(load);
}

export function useTrainerCoach() {
  const client = useCoachApi();
  const students = useResource(client.students);
  const invitations = useResource(client.outgoingWithProfiles);
  return { students, invitations };
}

export function useConnectedStudent(studentId: string) {
  const client = useCoachApi();
  const load = useCallback(async () =>
    connectedStudent('trainer', await client.students(), studentId) ?? null, [client, studentId]);
  return useResource(load);
}

export function useStudentWorkoutPlans(studentId: string) {
  const client = useCoachApi();
  const workouts = useWorkoutApi();
  const load = useCallback(async () => {
    const plans = await client.studentWorkoutPlans(studentId);
    const ids = [...new Set(plans.flatMap(plan => plan.exercises.map(item => item.exercise_id)))];
    const names = await Promise.all(ids.map(async id => {
      try {
        return [id, (await workouts.getExercise(id)).name] as const;
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return [id, 'Упражнение недоступно'] as const;
        throw error;
      }
    }));
    return { plans, names: Object.fromEntries(names) };
  }, [client, studentId, workouts]);
  return useResource(load);
}

export function useTrainerInvitation(studentId: string) {
  const client = useCoachApi();
  const load = useCallback(async () => {
    const [invitations, students] = await Promise.all([client.outgoing(), client.students()]);
    return {
      pending: invitations.some(item => item.student_id === studentId && item.status === 'PENDING'),
      connected: !!connectedStudent('trainer', students, studentId),
    };
  }, [client, studentId]);
  const availability = useResource(load);
  const mutation = useMutation();
  const [sent, setSent] = useState(false);
  const sentOnce = useRef(false);

  useEffect(() => {
    if (availability.data && !availability.data.pending && !availability.data.connected) {
      sentOnce.current = false;
      setSent(false);
    }
  }, [availability.data]);

  function send() {
    if (sentOnce.current || availability.loading || availability.error || !availability.data ||
        availability.data.pending || availability.data.connected) return;
    void mutation.run(async () => {
      try {
        await client.send(studentId);
      } catch (error) {
        if (error instanceof ApiError && error.status === 409) {
          await availability.reload();
          throw new Error('Не удалось отправить приглашение. Проверь текущий статус.');
        }
        throw error;
      }
      sentOnce.current = true;
      setSent(true);
      await availability.reload();
    });
  }

  return { availability, busy: mutation.busy, error: mutation.error, sent, send };
}

export function useCancelInvitation(id: string, reload: () => Promise<void>) {
  const client = useCoachApi();
  const mutation = useMutation();
  const [cancelled, setCancelled] = useState<Invitation>();
  const confirmed = useRef(false);

  function cancel() {
    if (confirmed.current) return;
    void mutation.run(async () => {
      const result = await client.cancel(id);
      confirmed.current = true;
      setCancelled(result);
      await reload();
    });
  }

  return { status: cancelled?.status, busy: mutation.busy, error: mutation.error, cancel };
}
