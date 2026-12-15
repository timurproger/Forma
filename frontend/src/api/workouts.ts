import type { ApiClient } from './client';
import type {
  Exercise, ExerciseDetail, ExerciseDraft, ExerciseFilters, ExerciseSet, HistoryWorkout, SetDraft,
  Workout, WorkoutCreateDraft, WorkoutDraft, WorkoutExercise, WorkoutFilters, WorkoutFromTemplateDraft, WorkoutStatus, WorkoutTemplate, WorkoutTemplateDraft,
  WorkoutDetailRead, WorkoutExercisePlanPatch,
} from '../types/workout';

const PAGE_SIZE = 100;
type Client = Pick<ApiClient, 'request'>;

export function workoutApi(client: Client) {
  function page<T>(path: string, filters: Record<string, string | undefined>, limit: number, offset = 0) {
    const query = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    for (const [key, value] of Object.entries(filters)) {
      if (value) query.set(key, value);
    }
    return client.request<T[]>(`${path}?${query}`);
  }

  async function all<T>(path: string, filters: Record<string, string | undefined>) {
    const items: T[] = [];
    for (let offset = 0; ; offset += PAGE_SIZE) {
      const result = await page<T>(path, filters, PAGE_SIZE, offset);
      items.push(...result);
      if (result.length < PAGE_SIZE) return items;
    }
  }

  const workout = (id: string) => `/workouts/${encodeURIComponent(id)}`;
  const items = (id: string) => `${workout(id)}/exercises/`;
  const item = (id: string, itemId: string) => `${items(id)}${encodeURIComponent(itemId)}`;
  const updateItem = (id: string, itemId: string, body: WorkoutExercisePlanPatch) =>
    client.request<WorkoutExercise>(item(id, itemId), { method: 'PATCH', body });
  const sets = (id: string, itemId: string) => `${item(id, itemId)}/sets/`;
  const templates = '/workout-templates/';
  const template = (id: string) => templates + encodeURIComponent(id);

  const getWorkout = (id: string) => client.request<Workout>(workout(id));
  const getItems = (id: string) => client.request<WorkoutExercise[]>(items(id));
  const getSets = (id: string, itemId: string) => client.request<ExerciseSet[]>(sets(id, itemId));
  const getExercise = (id: string) => client.request<Exercise>(`/exercises/${encodeURIComponent(id)}`);

  async function detail(id: string) {
    const { exercises: entries, ...info } = await client.request<WorkoutDetailRead>(`${workout(id)}/detail`);
    const catalog = new Map<string, Promise<Exercise>>();
    const exercises = await Promise.all([...entries].sort((a, b) => a.position - b.position).map(async (entry): Promise<ExerciseDetail> => {
      let exercise = catalog.get(entry.exercise_id);
      if (!exercise) {
        exercise = getExercise(entry.exercise_id);
        catalog.set(entry.exercise_id, exercise);
      }
      return { ...entry, workout_id: info.id, exercise: await exercise };
    }));
    return { workout: info, exercises };
  }

  const list = (filters: WorkoutFilters = {}) => all<Workout>('/workouts/', filters);

  async function history() {
    const completed = await list({ status: 'completed' });
    completed.sort((a, b) => Date.parse(b.completed_at ?? b.scheduled_at) -
      Date.parse(a.completed_at ?? a.scheduled_at));
    const rows: HistoryWorkout[] = [];
    for (let offset = 0; offset < completed.length; offset += 8) {
      rows.push(...await Promise.all(completed.slice(offset, offset + 8).map(async workout => ({
        workout, exerciseCount: (await getItems(workout.id)).length,
      }))));
    }
    return rows;
  }

  return {
    detail, getWorkout, getItems, getSets, getExercise, list, history,
    listTemplates: () => client.request<WorkoutTemplate[]>(templates),
    getTemplate: (id: string) => client.request<WorkoutTemplate>(template(id)),
    createTemplate: (body: WorkoutTemplateDraft) =>
      client.request<WorkoutTemplate>(templates, { method: 'POST', body }),
    updateTemplate: (id: string, body: Partial<WorkoutTemplateDraft>) =>
      client.request<WorkoutTemplate>(template(id), { method: 'PATCH', body }),
    removeTemplate: (id: string) =>
      client.request<void>(template(id), { method: 'DELETE' }),
    upcoming: async (start: string) => (await page<Workout>('/workouts/', { status: 'planned', date_from: start }, 1))[0],
    catalog: (filters: ExerciseFilters) => all<Exercise>('/exercises/', filters),
    create: (body: WorkoutCreateDraft) => client.request<Workout>('/workouts/', { method: 'POST', body }),
    createFromTemplate: (body: WorkoutFromTemplateDraft) =>
      client.request<Workout>('/workouts/from-template', { method: 'POST', body }),
    update: (id: string, body: Partial<WorkoutDraft & { status: WorkoutStatus }>) =>
      client.request<Workout>(workout(id), { method: 'PATCH', body }),
    remove: (id: string) => client.request<void>(workout(id), { method: 'DELETE' }),
    complete: (id: string) => client.request<Workout>(`${workout(id)}/complete`, { method: 'POST' }),
    createExercise: (body: ExerciseDraft) => client.request<Exercise>('/exercises/', { method: 'POST', body }),
    addItem: (id: string, exercise_id: string) =>
      client.request<WorkoutExercise>(items(id), { method: 'POST', body: { exercise_id } }),
    updateItem,
    moveItem: (id: string, itemId: string, position: number) => updateItem(id, itemId, { position }),
    removeItem: (id: string, itemId: string) => client.request<void>(item(id, itemId), { method: 'DELETE' }),
    addSet: (id: string, itemId: string, body: SetDraft) =>
      client.request<ExerciseSet>(sets(id, itemId), { method: 'POST', body }),
    updateSet: (id: string, itemId: string, setId: string, body: SetDraft) =>
      client.request<ExerciseSet>(`${sets(id, itemId)}${encodeURIComponent(setId)}`, { method: 'PATCH', body }),
    removeSet: (id: string, itemId: string, setId: string) =>
      client.request<void>(`${sets(id, itemId)}${encodeURIComponent(setId)}`, { method: 'DELETE' }),
  };
}
