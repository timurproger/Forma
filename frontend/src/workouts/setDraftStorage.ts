import AsyncStorage from '@react-native-async-storage/async-storage';
import type { MeasurementType } from '../types/workout';

export type SetFields = { type: MeasurementType; measurement: string; weight: string };
export type LocalSetDraft = SetFields & { number: number };

const key = (entryId: string) => `forma.workout-set-drafts.${entryId}`;

export function newSetDraft(number: number, type: MeasurementType): LocalSetDraft {
  return { number, type, measurement: '', weight: '' };
}

export function starterSetDrafts(type: MeasurementType): LocalSetDraft[] {
  return [1, 2, 3].map(number => newSetDraft(number, type));
}

export async function readSetDrafts(entryId: string): Promise<LocalSetDraft[]> {
  const value = await AsyncStorage.getItem(key(entryId));
  if (!value) return [];
  const drafts: unknown = JSON.parse(value);
  if (!Array.isArray(drafts)) return [];
  return drafts.filter(draft => draft && Number.isInteger(draft.number) && draft.number > 0
    && (draft.type === 'reps' || draft.type === 'time')
    && typeof draft.measurement === 'string' && typeof draft.weight === 'string');
}

export function writeSetDrafts(entryId: string, drafts: LocalSetDraft[]) {
  return drafts.length ? AsyncStorage.setItem(key(entryId), JSON.stringify(drafts)) : AsyncStorage.removeItem(key(entryId));
}
