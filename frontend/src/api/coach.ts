import type { ApiClient } from './client';
import type { UserProfile } from '../types/auth';
import type { TrainerWorkoutPlan } from '../types/workout';

export type PublicUser = Pick<UserProfile, 'id' | 'username' | 'role' | 'level'>;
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
export type OutgoingInvitation = Invitation & { student: PublicUser | null };
export type TrainerConnection = { id: string; created_at: string; user: PublicUser };
export type InvitationAction = 'accept' | 'decline';

const invitationsPath = '/users/me/invitations';
const outgoingPath = '/trainer/invitations';

function publicFields({ id, username, role, level }: PublicUser): PublicUser {
  return { id, username, role, level };
}

export function coachApi(client: Pick<ApiClient, 'request'>) {
  const outgoing = () => client.request<Invitation[]>(outgoingPath);
  const students = () => client.request<TrainerConnection[]>('/trainer/students');

  function profilesById() {
    const profiles = new Map<string, Promise<PublicUser | null>>();
    return (id: string) => {
      let profile = profiles.get(id);
      if (!profile) {
        profile = client.request<PublicUser>(`/users/${encodeURIComponent(id)}`).then(publicFields).catch((error: unknown) => {
          if (error instanceof Error && 'status' in error && error.status === 404) return null;
          throw error;
        });
        profiles.set(id, profile);
      }
      return profile;
    };
  }

  return {
    trainers: () => client.request<TrainerConnection[]>('/users/me/trainers'),
    students,
    studentWorkoutPlans: (studentId: string) => client.request<TrainerWorkoutPlan[]>(
      `/trainer/students/${encodeURIComponent(studentId)}/workouts`,
    ),
    outgoing,
    profile: async (username: string) =>
      publicFields(await client.request<PublicUser>(`/users/by-username/${encodeURIComponent(username)}`)),
    send: (student_id: string) =>
      client.request<Invitation>(outgoingPath, { method: 'POST', body: { student_id } }),
    cancel: (id: string) =>
      client.request<Invitation>(`${outgoingPath}/${encodeURIComponent(id)}`, { method: 'DELETE' }),
    async outgoingWithProfiles(): Promise<OutgoingInvitation[]> {
      const invitations = await outgoing();
      const profile = profilesById();
      return Promise.all(invitations.map(async invitation => ({ ...invitation, student: await profile(invitation.student_id) })));
    },
    async pendingInvitations(): Promise<IncomingInvitation[]> {
      const invitations = await client.request<Invitation[]>(invitationsPath);
      const profile = profilesById();
      return Promise.all(invitations.filter(invitation => invitation.status === 'PENDING').map(async invitation =>
        ({ ...invitation, trainer: await profile(invitation.trainer_id) })));
    },
    respond: (id: string, action: InvitationAction) => client.request<Invitation>(
      `${invitationsPath}/${encodeURIComponent(id)}/${action}`, { method: 'POST' },
    ),
  };
}
