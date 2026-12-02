import type { Registration, TrainingLevel, UserRole } from '../types/auth';

export const roles: readonly { value: UserRole; label: string }[] = [
  { value: 'student', label: 'Ученик' },
  { value: 'trainer', label: 'Тренер' },
];

export const levels: readonly { value: TrainingLevel; label: string }[] = [
  { value: 'beginner', label: 'Начинающий' },
  { value: 'intermediate', label: 'Средний' },
  { value: 'advanced', label: 'Продвинутый' },
];

export function validateUsername(username: string) {
  const length = Array.from(username.trim()).length;
  return length < 3 || length > 50 ? 'Имя должно содержать от 3 до 50 символов.' : undefined;
}

export function validateRegistration(data: Registration, confirmation: string) {
  const fields: Record<string, string> = {};
  const nameError = validateUsername(data.username);
  if (nameError) fields.username = nameError;
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/u.test(data.email) || data.email.length > 255) {
    fields.email = 'Укажи корректный адрес электронной почты.';
  }
  const length = Array.from(data.password).length;
  if (length < 8 || length > 128) fields.password = 'Пароль должен содержать от 8 до 128 символов.';
  if (data.password !== confirmation) fields.confirmation = 'Пароли должны совпадать.';
  return fields;
}
