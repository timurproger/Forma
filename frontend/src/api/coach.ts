import type { ApiClient } from './client';
import type { UserProfile } from '../types/auth';

type PublicUser = Omit<UserProfile, 'email'>;
type InvitationStatus = 'PENDING' | 'ACCEPTED' | 'DECLINED' | 'CANCELLED';

export type Invitation = {
  id: string;
  trainer_id: string;
  student_id: string;
  status: InvitationStatus;
  created_at: string;
  responded_at: string | null;
};

export type IncomingInvitation = Invitation & { trainer: PublicUser | null };
export type TrainerConnection = { id: string; created_at: string; user: PublicUser };
export type InvitationAction = 'accept' | 'decline';

const invitationsPath = '/users/me/invitations';

export function coachApi(client: Pick<ApiClient, 'request'>) {
  return {
    trainers: () => client.request<TrainerConnection[]>('/users/me/trainers'),
    async pendingInvitations(): Promise<IncomingInvitation[]> {
      const invitations = await client.request<Invitation[]>(invitationsPath);
      const profiles = new Map<string, Promise<PublicUser | null>>();
      return Promise.all(invitations.filter(invitation => invitation.status === 'PENDING').map(async invitation => {
        let profile = profiles.get(invitation.trainer_id);
        if (!profile) {
          profile = client.request<PublicUser>(`/users/${encodeURIComponent(invitation.trainer_id)}`).catch((error: unknown) => {
            if (error instanceof Error && 'status' in error && error.status === 404) return null;
            throw error;
          });
          profiles.set(invitation.trainer_id, profile);
        }
        return { ...invitation, trainer: await profile };
      }));
    },
    respond: (id: string, action: InvitationAction) => client.request<Invitation>(
      `${invitationsPath}/${encodeURIComponent(id)}/${action}`, { method: 'POST' },
    ),
  };
}
