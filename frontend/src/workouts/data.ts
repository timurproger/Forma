import type { ExerciseSet, MeasurementType, SetDraft, Workout, WorkoutExercise, WorkoutSetRead, WorkoutStatus } from '../types/workout';

const pad = (value: number) => String(value).padStart(2, '0');
const MAX_INTEGER = 2_147_483_647;
export const weeklyGoal = 4;
export const statusLabels: Record<WorkoutStatus, string> = {
  planned: 'Запланирована', completed: 'Завершена', cancelled: 'Отменена',
};
export const measurementLabels: Record<MeasurementType, string> = { reps: 'Повторения', time: 'Время' };
export const isEditable = (workout: Workout) => workout.status === 'planned';
export const workoutDetailSection = (workout: Workout) =>
  workout.status === 'completed' ? 'Записанные результаты' : 'Упражнения';

export function setSummary(set: Pick<ExerciseSet, 'set_number' | 'weight_kg'> &
  Partial<Pick<ExerciseSet, 'repetitions' | 'duration_seconds'>>) {
  const values = [
    set.repetitions != null && `${set.repetitions} повт.`,
    set.duration_seconds != null && `${set.duration_seconds} сек.`,
    set.weight_kg != null && `${set.weight_kg} кг`,
  ].filter(Boolean);
  return `${set.set_number}. ${values.join(' · ')}`;
}
export const localDay = (date: Date) => `${String(date.getFullYear()).padStart(4, '0')}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
export const localTime = (date: Date) => `${pad(date.getHours())}:${pad(date.getMinutes())}`;

export function scheduledAt(day: string, time: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || !/^\d{2}:\d{2}$/.test(time) || day.startsWith('0000')) {
    throw new Error('Введи дату в формате ГГГГ-ММ-ДД и время в формате ЧЧ:ММ.');
  }
  const value = new Date(`${day}T${time}:00`);
  if (Number.isNaN(value.getTime()) || localDay(value) !== day || localTime(value) !== time) {
    throw new Error('Проверь дату и время по местному часовому поясу.');
  }
  return value.toISOString();
}

export function monthFilters(month: Date) {
  const start = new Date(month.getFullYear(), month.getMonth(), 1);
  const end = new Date(month.getFullYear(), month.getMonth() + 1, 1);
  return { date_from: start.toISOString(), date_to: new Date(end.getTime() - 1).toISOString() };
}

export function workoutsByDay(workouts: Workout[]) {
  const days = new Map<string, Workout[]>();
  for (const workout of workouts) {
    const key = localDay(new Date(workout.scheduled_at));
    const entries = days.get(key) ?? [];
    entries.push(workout);
    days.set(key, entries);
  }
  return days;
}

export function completionSummary(workouts: Workout[], now: Date) {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate() - (now.getDay() + 6) % 7);
  const end = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 7);
  const completed = workouts.flatMap(workout => workout.completed_at
    ? [{ workout, time: Date.parse(workout.completed_at) }] : []);
  return {
    weekly: completed.filter(({ time }) => time >= start.getTime() && time < end.getTime()).length,
    total: completed.length,
    recent: completed.sort((a, b) => b.time - a.time).slice(0, 3).map(({ workout }) => workout),
  };
}

export function exerciseSetRows(plan: WorkoutSetRead[], facts: WorkoutSetRead[], draftNumbers: number[]) {
  const planned = new Map(plan.map(set => [set.set_number, set]));
  const recorded = new Map(facts.map(set => [set.set_number, set]));
  return [...new Set([...planned.keys(), ...recorded.keys(), ...draftNumbers])]
    .sort((a, b) => a - b)
    .map(number => ({ number, plan: planned.get(number), fact: recorded.get(number) }));
}

export function setMeasurementType(set: WorkoutSetRead, preferred: MeasurementType): MeasurementType {
  if (set.repetitions != null && set.duration_seconds == null) return 'reps';
  if (set.duration_seconds != null && set.repetitions == null) return 'time';
  return preferred;
}

export function setPayload(type: MeasurementType, setNumber: number, measurement: string, weight: string,
  clearPreviousMeasurement = false): SetDraft {
  const count = Number(measurement);
  if (!/^\d+$/.test(measurement) || count < 1 || count > MAX_INTEGER) {
    throw new Error(type === 'reps' ? 'Введи положительное число повторений.' : 'Введи длительность в целых секундах.');
  }
  if (!Number.isInteger(setNumber) || setNumber < 1 || setNumber > MAX_INTEGER) {
    throw new Error('Достигнут предел номера подхода.');
  }
  const decimal = weight.trim().replace(',', '.');
  if (type === 'reps' && !decimal) throw new Error('Введи вес в килограммах. Для собственного веса укажи 0.');
  if (decimal && !/^\d{1,5}(\.\d{1,2})?$/.test(decimal)) {
    throw new Error('Введи вес от 0 до 99999,99 кг с точностью до двух знаков.');
  }
  return {
    set_number: setNumber, weight_kg: decimal || null,
    ...(type === 'reps'
      ? { repetitions: count, ...(clearPreviousMeasurement ? { duration_seconds: null } : {}) }
      : { duration_seconds: count, ...(clearPreviousMeasurement ? { repetitions: null } : {}) }),
  };
}

export function reorderSteps(entries: WorkoutExercise[], index: number, direction: -1 | 1) {
  const current = entries[index];
  const neighbor = entries[index + direction];
  if (!current || !neighbor) return [];
  const occupied = new Set(entries.map(entry => entry.position));
  let temporary = 0;
  while (occupied.has(temporary)) temporary++;
  return [
    { id: current.id, position: temporary },
    { id: neighbor.id, position: current.position },
    { id: current.id, position: neighbor.position },
  ];
}
