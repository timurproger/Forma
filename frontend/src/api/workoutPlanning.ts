import type { TrainerConnection } from './coach';
import type { UserRole } from '../types/auth';
import type { TemplateSetDraft, TrainerWorkoutPlan } from '../types/workout';

export type UnavailableWorkoutFeature = { available: false; reason: string };

export const workoutLibrary: UnavailableWorkoutFeature = {
  available: false,
  reason: 'Сервер пока не поддерживает сохранение шаблонов и планирование из библиотеки.',
};

export function connectedStudent(role: UserRole, students: TrainerConnection[], id: unknown) {
  if (role !== 'trainer' || typeof id !== 'string') return undefined;
  return students.find(({ user }) => user.id === id && user.role === 'student')?.user;
}

export function canManageStudentPlan(plan: TrainerWorkoutPlan, trainerId: string, studentId: string) {
  return plan.status === 'planned' && plan.created_by_id === trainerId && plan.user_id === studentId;
}

export type TemplateSetFields = Record<keyof TemplateSetDraft, string>;

export function templateSetFields(set?: Partial<TemplateSetDraft>): TemplateSetFields {
  return {
    repetitions: set?.repetitions?.toString() ?? '',
    duration_seconds: set?.duration_seconds?.toString() ?? '',
    weight_kg: set?.weight_kg ?? '',
  };
}

export function templateSetPayload(fields: TemplateSetFields): TemplateSetDraft {
  function integer(input: string, minimum: number, message: string) {
    const text = input.trim();
    if (!text) return null;
    const value = Number(text);
    if (!/^\d+$/.test(text) || value < minimum || value > 2_147_483_647) throw new Error(message);
    return value;
  }
  const weight = fields.weight_kg.trim().replace(',', '.');
  if (weight && !/^\d{1,5}(\.\d{1,2})?$/.test(weight)) {
    throw new Error('Введи вес от 0 до 99999,99 кг с точностью до двух знаков.');
  }
  return {
    repetitions: integer(fields.repetitions, 0, 'Введи целое число повторений от нуля.'),
    duration_seconds: integer(fields.duration_seconds, 1, 'Введи положительную длительность в целых секундах.'),
    weight_kg: weight || null,
  };
}
