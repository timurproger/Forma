import legacyExercises from '../../static/exercises.js';
import type { Exercise, ExerciseDraft } from '../types/workout';

const normalized = (name: string) => name.trim().toLocaleLowerCase('ru-RU');

export const starterExercises = legacyExercises.map(({ name, category, slug }) => ({
  name,
  slug,
  muscle_group: category,
  measurement_type: slug === 'plank' ? 'time' as const : 'reps' as const,
}));

export type CatalogEntry = ExerciseDraft & { id?: string; slug?: string };
type CatalogApi = {
  catalog(filters: { search?: string }): Promise<Exercise[]>;
  createExercise(draft: ExerciseDraft): Promise<Exercise>;
};

export function catalogEntries(remote: Exercise[]): CatalogEntry[] {
  const registered = new Map(remote.map(exercise => [normalized(exercise.name), exercise]));
  const starters = starterExercises.map(starter => {
    const key = normalized(starter.name);
    const match = registered.get(key);
    return match ? { ...starter, id: match.id, measurement_type: match.measurement_type } : starter;
  });
  const starterNames = new Set(starters.map(starter => normalized(starter.name)));
  return [...starters, ...remote.filter(exercise => !starterNames.has(normalized(exercise.name)))];
}

export function filterCatalog(entries: CatalogEntry[], search: string, group: string) {
  return entries.filter(entry => normalized(entry.name).includes(normalized(search))
    && (!group || entry.muscle_group === group));
}

export async function resolveExercise(api: CatalogApi, draft: ExerciseDraft, starter = false) {
  const find = async () => {
    const matches = await api.catalog({ search: draft.name });
    return matches.find(exercise => exercise.name === draft.name)
      ?? matches.find(exercise => normalized(exercise.name) === normalized(draft.name));
  };
  const existing = await find();
  if (existing) return { exercise: existing, needsConfirmation: !starter };
  try {
    return { exercise: await api.createExercise(draft), needsConfirmation: false };
  } catch (error) {
    if (!(error instanceof Error && 'status' in error && error.status === 409)) throw error;
    const concurrent = await find();
    if (!concurrent) throw error;
    return { exercise: concurrent, needsConfirmation: !starter };
  }
}
