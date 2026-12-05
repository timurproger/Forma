export type UserRole = 'student' | 'trainer';
export type TrainingLevel = 'beginner' | 'intermediate' | 'advanced';

export type UserProfile = {
  id: string;
  username: string;
  email: string;
  role: UserRole;
  level: TrainingLevel;
};

export type Credentials = { email: string; password: string };
export type Registration = Credentials & Pick<UserProfile, 'username' | 'role' | 'level'>;
export type ProfileUpdate = Partial<Pick<UserProfile, 'username' | 'level'>>;
export type TokenResponse = { access_token: string; refresh_token: string; token_type: 'bearer' };
