import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import test from 'node:test';
import { ApiError } from '../src/api/client.ts';
import { catalogEntries, filterCatalog, resolveExercise, starterExercises } from '../src/workouts/catalog.ts';
import type { Exercise, ExerciseDraft } from '../src/types/workout.ts';

const plank = starterExercises.find(item => item.slug === 'plank')!;
const { slug: _slug, ...plankDraft } = plank;
const savedPlank = { ...plankDraft, id: 'server-plank' };
const custom: ExerciseDraft = { name: 'Своя планка', muscle_group: 'Кор', measurement_type: 'time' };

test('bundles all original exercises and SVGs and filters by name and category', () => {
  assert.equal(starterExercises.length, 20);
  assert.equal(new Set(starterExercises.map(exercise => exercise.slug)).size, 20);
  for (const slug of [...starterExercises.map(exercise => exercise.slug), 'custom']) {
    assert.ok(existsSync(new URL(`../static/exercises/${slug}.svg`, import.meta.url)), slug);
  }
  const entries = catalogEntries([savedPlank, { ...custom, id: 'server-custom' }]);
  assert.equal(entries.length, 21);
  assert.deepEqual(filterCatalog(entries, ' ПЛАНКА ', 'Кор').map(item => item.id), ['server-plank', 'server-custom']);
  assert.deepEqual(filterCatalog(entries, 'планка', 'Ноги'), []);
  assert.equal(filterCatalog(entries, '', 'Грудь').length, 3);
});

test('first starter selection creates once and a fresh picker reuses the server UUID', async () => {
  const saved: Exercise[] = [];
  let writes = 0;
  const api = {
    catalog: async () => [...saved],
    createExercise: async (draft: ExerciseDraft) => {
      writes++;
      saved.push({ ...draft, id: savedPlank.id });
      return saved[0];
    },
  };
  assert.equal((await resolveExercise(api, plankDraft, true)).exercise.id, savedPlank.id);
  assert.deepEqual(await resolveExercise({ ...api }, plankDraft, true), {
    exercise: savedPlank, needsConfirmation: false,
  });
  assert.equal(writes, 1);
});

test('custom exercise accepts both types and duplicate names require confirmation', async () => {
  for (const type of ['reps', 'time'] as const) {
    const draft = { ...custom, measurement_type: type };
    const saved: Exercise[] = [];
    const api = {
      catalog: async () => [...saved],
      createExercise: async (payload: ExerciseDraft) => {
        assert.deepEqual(payload, draft);
        const row = { ...payload, id: 'server-custom' };
        saved.push(row);
        return row;
      },
    };
    assert.deepEqual(await resolveExercise(api, draft), { exercise: saved[0], needsConfirmation: false });
    assert.deepEqual(await resolveExercise(api, draft), { exercise: saved[0], needsConfirmation: true });
  }
});

test('409 after a concurrent insert reuses the actual row and preserves real failures', async () => {
  let lookups = 0;
  const existing = { ...custom, id: 'other-client' };
  const duplicate = new ApiError(409, 'Duplicate');
  const createExercise = async () => { throw duplicate; };
  const api = { catalog: async () => ++lookups === 1 ? [] : [existing], createExercise };
  assert.deepEqual(await resolveExercise(api, custom), { exercise: existing, needsConfirmation: true });
  await assert.rejects(resolveExercise({ catalog: async () => [], createExercise }, custom), { status: 409 });

  for (const status of [401, null]) {
    const failure = new ApiError(status, 'Request failed');
    await assert.rejects(resolveExercise({
      catalog: async () => [],
      createExercise: async () => { throw failure; },
    }, custom), error => error === failure);
  }
});
