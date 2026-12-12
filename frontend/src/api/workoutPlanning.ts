import type { TrainerConnection } from './coach';
import type { UserRole } from '../types/auth';

export type UnavailableWorkoutFeature = { available: false; reason: string };

export const workoutLibrary: UnavailableWorkoutFeature = {
  available: false,
  reason: 'Сервер пока не поддерживает сохранение шаблонов и планирование из библиотеки.',
};

export const studentAssignments: UnavailableWorkoutFeature = {
  available: false,
  reason: 'Сервер пока не поддерживает назначение тренировок ученикам и просмотр их назначений.',
};
export function connectedStudent(role: UserRole, students: TrainerConnection[], id: unknown) {
  if (role !== 'trainer' || typeof id !== 'string') return undefined;
  return students.find(({ user }) => user.id === id && user.role === 'student')?.user;
}
