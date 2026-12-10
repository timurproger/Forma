import type { coachApi, InvitationAction } from '../api/coach';

export function invitationError(error: unknown) {
  if (error instanceof Error && 'status' in error) {
    switch (error.status) {
      case 401: return 'Сессия истекла. Войди снова.';
      case 403: return 'У тебя нет доступа к этому приглашению.';
      case 404: return 'Приглашение больше недоступно. Обнови список.';
      case 409: return 'Не удалось ответить на приглашение. Обнови список и проверь его статус.';
    }
  }
  return error instanceof Error ? error.message : 'Не удалось ответить на приглашение. Попробуй ещё раз.';
}

export function createInvitationResponder(options: Pick<ReturnType<typeof coachApi>, 'respond'> & {
  reloadInvitations: () => Promise<void>;
  reloadTrainers: () => Promise<void>;
  onConfirmed: (id: string, action: InvitationAction) => void;
  onState: (id: string, state: { busy?: boolean; error?: string }) => void;
}) {
  const active = new Set<string>();
  const confirmed = new Set<string>();

  return async (id: string, action: InvitationAction) => {
    if (active.has(id) || confirmed.has(id)) return;
    active.add(id);
    options.onState(id, { busy: true });
    try {
      await options.respond(id, action);
      confirmed.add(id);
      options.onConfirmed(id, action);
      await Promise.all([
        options.reloadInvitations(),
        action === 'accept' ? options.reloadTrainers() : undefined,
      ]);
      options.onState(id, {});
    } catch (error) {
      options.onState(id, { error: invitationError(error) });
    } finally {
      active.delete(id);
    }
  };
}
