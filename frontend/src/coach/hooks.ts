import { useMemo, useState } from 'react';
import { coachApi } from '../api/coach';
import { useAuth } from '../auth/AuthProvider';
import { useResource } from '../workouts/hooks';
import { createInvitationResponder } from './actions';

export function useStudentCoach() {
  const { api } = useAuth();
  const client = useMemo(() => coachApi(api), [api]);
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
