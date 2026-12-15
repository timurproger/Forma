import assert from 'node:assert/strict';
import test from 'node:test';
import { ApiClient, ApiError } from '../src/api/client.ts';
import { templateSetPayload } from '../src/api/workoutPlanning.ts';
import { workoutApi } from '../src/api/workouts.ts';
import { completionSummary, exerciseSetRows, isEditable, localDay, monthFilters, reorderSteps, scheduledAt, setMeasurementType, setPayload, workoutsByDay } from '../src/workouts/data.ts';
import type { Workout, WorkoutTemplate } from '../src/types/workout.ts';

const workout: Workout = {
  id: 'w', user_id: 'u', name: 'План', scheduled_at: scheduledAt('2026-07-14', '19:30'),
  created_at: '2026-07-10T00:00:00Z', completed_at: null, status: 'planned',
};
const workoutDetail = { ...workout, template_id: null, created_by_id: 'u' };
const exercise = { id: 'catalog', name: 'Планка', muscle_group: 'Кор', measurement_type: 'time' };
const item = { id: 'item', workout_id: 'w', exercise_id: 'catalog', position: 0, notes: null };
const prefix = '/api';
const itemsPath = '/workouts/w/exercises/';
const setsPath = itemsPath + 'item/sets/';
type Step = { method: string; path: string; body?: object; response?: object; status?: number };

async function scenario(steps: Step[], run: (api: ReturnType<typeof workoutApi>) => Promise<void>) {
  let index = 0;
  let mismatch: unknown;
  const client = new ApiClient('http://127.0.0.1:8000', {
    async read() { return null; }, async write() {}, async remove() {},
  }, async (url, init) => {
    try {
      const expected = steps[index++];
      assert.ok(expected, `Unexpected request ${String(url)}`);
      const actual = new URL(String(url));
      assert.equal(actual.pathname + actual.search, prefix + expected.path);
      assert.equal(init?.method, expected.method);
      assert.equal(init?.redirect, 'error');
      assert.equal(new Headers(init?.headers).get('Authorization'), 'Bearer test-access');
      assert.deepEqual(init?.body ? JSON.parse(String(init.body)) : undefined, expected.body);
      return expected.status === 204 ? new Response(null, { status: 204 })
        : Response.json(expected.response ?? {}, { status: expected.status ?? 200 });
    } catch (error) {
      mismatch = error;
      throw error;
    }
  });
  await client.startSession({ access_token: 'test-access', refresh_token: 'test-refresh', token_type: 'bearer' });
  try {
    await run(workoutApi(client));
  } finally {
    if (mismatch) throw mismatch;
    assert.equal(index, steps.length);
  }
}

test('creates a workout using local date/time, saves an edit, reloads it and deletes it', async () => {
  const draft = { name: workout.name, scheduled_at: workout.scheduled_at };
  const changed = { ...draft, name: 'Силовая', scheduled_at: scheduledAt('2026-07-15', '20:00') };
  await scenario([
    { method: 'POST', path: '/workouts/', body: draft, status: 201, response: workout },
    { method: 'PATCH', path: '/workouts/w', body: changed, response: { ...workout, ...changed } },
    { method: 'GET', path: '/workouts/w/detail', response: { ...workoutDetail, ...changed, exercises: [] } },
    { method: 'DELETE', path: '/workouts/w', status: 204 },
  ], async api => {
    const created = await api.create(draft);
    await api.update(created.id, changed);
    assert.deepEqual(await api.detail(created.id), { workout: { ...workoutDetail, ...changed }, exercises: [] });
    assert.equal(await api.remove(created.id), undefined);
  });
  assert.equal(new Date(workout.scheduled_at).getHours(), 19);
  assert.throws(() => scheduledAt('2026-02-29', '18:00'));
  assert.throws(() => scheduledAt('2026-01-01', '24:00'));
});

test('filters catalog on the server and attaches the same exercise twice', async () => {
  const repeated = { ...item, id: 'repeated', position: 1 };
  const entries = [repeated, item].map(({ workout_id: _id, ...entry }) => ({ ...entry, sets: [], planned_sets: [] }));
  await scenario([
    { method: 'POST', path: '/exercises/', body: {
      name: exercise.name, muscle_group: exercise.muscle_group, measurement_type: 'time',
    }, status: 201, response: exercise },
    { method: 'GET', path: '/exercises/?limit=100&offset=0&search=%D0%9F%D0%BB&muscle_group=%D0%9A%D0%BE%D1%80', response: [exercise] },
    { method: 'POST', path: itemsPath, body: { exercise_id: exercise.id }, response: item, status: 201 },
    { method: 'POST', path: itemsPath, body: { exercise_id: exercise.id }, response: repeated, status: 201 },
    { method: 'GET', path: '/workouts/w/detail', response: { ...workoutDetail, exercises: entries } },
    { method: 'GET', path: '/exercises/catalog', response: exercise },
    { method: 'DELETE', path: itemsPath + 'repeated', status: 204 },
  ], async api => {
    await api.createExercise({ name: exercise.name, muscle_group: exercise.muscle_group, measurement_type: 'time' });
    const [found] = await api.catalog({ search: 'Пл', muscle_group: 'Кор' });
    await api.addItem('w', found.id);
    await api.addItem('w', found.id);
    const loaded = await api.detail('w');
    assert.deepEqual(loaded.exercises.map(entry => [entry.id, entry.exercise.name]), [['item', 'Планка'], ['repeated', 'Планка']]);
    await api.removeItem('w', repeated.id);
  });
});

test('adds and edits REPS and TIME sets using precise Decimal strings and only the applicable measurement', async () => {
  const reps = { set_number: 1, repetitions: 12, weight_kg: '60.05' };
  const editedReps = { ...reps, repetitions: 10, weight_kg: '70.15' };
  const time = { set_number: 2, duration_seconds: 45, weight_kg: null };
  const editedTime = { ...time, duration_seconds: 50, weight_kg: '0' };
  await scenario([
    { method: 'POST', path: setsPath, body: reps, status: 201, response: { ...reps, id: 'reps' } },
    { method: 'PATCH', path: setsPath + 'reps', body: editedReps, response: { ...editedReps, id: 'reps' } },
    { method: 'POST', path: setsPath, body: time, status: 201, response: { ...time, id: 'time' } },
    { method: 'PATCH', path: setsPath + 'time', body: editedTime, response: { ...editedTime, id: 'time' } },
    { method: 'DELETE', path: setsPath + 'time', status: 204 },
  ], async api => {
    const first = await api.addSet('w', 'item', setPayload('reps', 1, '12', '60,05'));
    await api.updateSet('w', 'item', first.id, setPayload('reps', 1, '10', '70.15'));
    const second = await api.addSet('w', 'item', setPayload('time', 2, '45', ''));
    await api.updateSet('w', 'item', second.id, setPayload('time', 2, '50', '0'));
    await api.removeSet('w', 'item', second.id);
  });
  assert.throws(() => setPayload('time', 1, '0', ''));
  assert.throws(() => setPayload('reps', 1, '2', '1.234'));
  assert.throws(() => setPayload('reps', 1, '2.5', '-1'));
  assert.throws(() => setPayload('reps', 1, '2', '-1'));
});

test('switches an existing set in either direction and reads its saved type independently of the catalog', async () => {
  const savedReps = { id: 'set-1', workout_exercise_id: 'item', set_number: 1,
    repetitions: 12, duration_seconds: null, weight_kg: '5.00' };
  const time = { set_number: 1, duration_seconds: 45, repetitions: null, weight_kg: null };
  const reps = { set_number: 1, repetitions: 10, duration_seconds: null, weight_kg: '5' };
  const savedTime = { ...savedReps, ...time };
  await scenario([
    { method: 'PATCH', path: setsPath + savedReps.id, body: time, response: savedTime },
    { method: 'GET', path: '/workouts/w/detail', response: { ...workoutDetail, exercises: [{
      id: item.id, exercise_id: item.exercise_id, position: 0, notes: null,
      planned_sets: [],
      sets: [{ id: savedTime.id, ...time }],
    }] } },
    { method: 'GET', path: '/exercises/catalog', response: { ...exercise, measurement_type: 'reps' } },
    { method: 'PATCH', path: setsPath + savedReps.id, body: reps, response: { ...savedTime, ...reps } },
  ], async api => {
    await api.updateSet('w', 'item', savedReps.id, setPayload('time', 1, '45', '', true));
    const [entry] = (await api.detail('w')).exercises;
    assert.equal(setMeasurementType(entry.sets[0], entry.exercise.measurement_type), 'time');
    const edited = await api.updateSet('w', 'item', savedReps.id, setPayload('reps', 1, '10', '5', true));
    assert.equal(setMeasurementType(edited, 'time'), 'reps');
  });
  assert.throws(() => setPayload('reps', 1, '', ''));
  assert.throws(() => setPayload('reps', 1, '12', ''));
  assert.equal(setPayload('reps', 1, '12', '0').weight_kg, '0');
  assert.throws(() => setPayload('time', 1, '2147483648', ''));
});

test('loads an inclusive calendar month by local dates and follows list pagination', async () => {
  const filters = monthFilters(new Date(2026, 6, 15));
  assert.equal(localDay(new Date(filters.date_from)), '2026-07-01');
  assert.equal(localDay(new Date(filters.date_to)), '2026-07-31');
  assert.equal(new Date(filters.date_to).getMilliseconds(), 999);
  const suffix = '&' + new URLSearchParams(filters);
  await scenario([
    { method: 'GET', path: '/workouts/?limit=100&offset=0' + suffix, response: Array(100).fill(workout) },
    { method: 'GET', path: '/workouts/?limit=100&offset=100' + suffix, response: [{ ...workout, id: 'another' }] },
  ], async api => {
    const days = workoutsByDay(await api.list(filters));
    assert.equal(days.get('2026-07-14')?.length, 101);
    assert.equal(days.has('2026-07-15'), false);
  });
});

test('completion turns editing off, failed API mutations reject, and goal uses completion date', async () => {
  const completed = { ...workout, completed_at: scheduledAt('2026-07-20', '09:00'), status: 'completed' } as const;
  const earlier = { ...completed, id: 'old', completed_at: scheduledAt('2026-07-19', '21:00') };
  await scenario([
    { method: 'POST', path: '/workouts/w/complete', response: completed },
    { method: 'PATCH', path: '/workouts/w', body: { name: 'Закрыта' }, status: 409 },
  ], async api => {
    assert.equal(isEditable(workout), true);
    assert.equal(isEditable(await api.complete('w')), false);
    await assert.rejects(api.update('w', { name: 'Закрыта' }), (error: unknown) =>
      error instanceof ApiError && error.status === 409 && /конфликт/.test(error.message));
  });
  assert.equal(isEditable({ ...workout, status: 'cancelled' }), false);
  assert.deepEqual(completionSummary([earlier, completed], new Date(2026, 6, 21)), {
    weekly: 1, total: 2, recent: [completed, earlier],
  });
});

test('moves adjacent exercises through unique positions without colliding', () => {
  const entries = [item, { ...item, id: 'other', position: 1 }];
  const positions = new Map(entries.map(({ id, position }) => [id, position]));
  for (const { id, position } of reorderSteps(entries, 1, -1)) {
    assert.ok(![...positions.values()].includes(position));
    positions.set(id, position);
  }
  assert.equal(positions.get(item.id), 1);
  assert.equal(positions.get('other'), 0);
  assert.deepEqual(reorderSteps(entries, 0, -1), []);
});

test('history loads completed records only, counts exercises and sorts by actual completion', async () => {
  const first: Workout = { ...workout, status: 'completed', completed_at: '2026-07-14T22:00:00Z' };
  const last: Workout = { ...first, id: 'later', completed_at: '2026-07-16T22:00:00Z' };
  await scenario([
    { method: 'GET', path: '/workouts/?limit=100&offset=0&status=completed', response: [first, last] },
    { method: 'GET', path: '/workouts/later/exercises/', response: [item, { ...item, id: 'second' }] },
    { method: 'GET', path: itemsPath, response: [] },
  ], async api => assert.deepEqual(await api.history(), [
    { workout: last, exerciseCount: 2 },
    { workout: first, exerciseCount: 0 },
  ]));
});

test('history propagates backend errors and returns no rows when the server has no completed workouts', async () => {
  const path = '/workouts/?limit=100&offset=0&status=completed';
  await scenario([
    { method: 'GET', path, status: 500 },
    { method: 'GET', path, response: [] },
  ], async api => {
    await assert.rejects(api.history(), { status: 500 });
    assert.deepEqual(await api.history(), []);
  });
});

test('template library uses the CRUD contract without sending dates or generated positions', async () => {
  const path = '/workout-templates/';
  const plan = templateSetPayload({ repetitions: '0', duration_seconds: '30', weight_kg: '12,50' });
  assert.deepEqual(plan, { repetitions: 0, duration_seconds: 30, weight_kg: '12.50' });
  const draft = { name: 'План', exercises: [{ exercise_id: 'catalog', sets: [plan] }] };
  const saved = { id: 'template', user_id: 'u', name: draft.name, created_at: workout.created_at,
    updated_at: workout.created_at, exercises: [
      { id: 'entry', exercise_id: 'catalog', position: 0, sets: [{ ...plan, id: 'set', set_number: 1 }] },
    ] };
  await scenario([
    { method: 'GET', path, response: [] },
    { method: 'POST', path, status: 201, body: draft, response: saved },
    { method: 'GET', path: path + saved.id, response: saved },
    { method: 'PATCH', path: path + saved.id, body: { name: 'Обновлённый план' },
      response: { ...saved, name: 'Обновлённый план' } },
    { method: 'GET', path, response: [{ ...saved, name: 'Обновлённый план' }] },
    { method: 'DELETE', path: path + saved.id, status: 204 },
    { method: 'GET', path, response: [] },
  ], async api => {
    assert.deepEqual(await api.listTemplates(), []);
    assert.deepEqual(await api.createTemplate(draft), saved);
    assert.deepEqual(await api.getTemplate(saved.id), saved);
    await api.updateTemplate(saved.id, { name: 'Обновлённый план' });
    assert.equal((await api.listTemplates())[0].name, 'Обновлённый план');
    assert.equal(await api.removeTemplate(saved.id), undefined);
    assert.deepEqual(await api.listTemplates(), []);
  });
});

test('template requests preserve API errors and validate nullable plan fields', async () => {
  await scenario([
    { method: 'GET', path: '/workout-templates/', status: 403 },
    { method: 'GET', path: '/workout-templates/missing', status: 404 },
    { method: 'POST', path: '/workout-templates/', body: { name: 'План', exercises: [] }, status: 422 },
  ], async api => {
    await assert.rejects(api.listTemplates(), { status: 403 });
    await assert.rejects(api.getTemplate('missing'), { status: 404 });
    await assert.rejects(api.createTemplate({ name: 'План', exercises: [] }), { status: 422 });
  });
  const fields = { repetitions: '', duration_seconds: '', weight_kg: '' };
  assert.deepEqual(templateSetPayload(fields), { repetitions: null, duration_seconds: null, weight_kg: null });
  assert.throws(() => templateSetPayload({ ...fields, repetitions: '-1' }));
  assert.throws(() => templateSetPayload({ ...fields, duration_seconds: '0' }));
  assert.throws(() => templateSetPayload({ ...fields, weight_kg: '1.234' }));
});

test('schedules a template and a one-off workout, then reads both on the selected day', async () => {
  const planned = { ...workout, name: 'Шаблон' };
  const draft = { name: 'Разовая', scheduled_at: planned.scheduled_at };
  const fromTemplate = { template_id: 'template', scheduled_at: planned.scheduled_at };
  const single = { ...planned, id: 'single', ...draft };
  const path = '/workouts/?limit=100&offset=0&status=planned';
  await scenario([
    { method: 'POST', path: '/workouts/from-template', body: fromTemplate, status: 422 },
    { method: 'POST', path: '/workouts/from-template', body: fromTemplate, status: 201, response: planned },
    { method: 'POST', path: '/workouts/', body: draft, status: 201, response: single },
    { method: 'GET', path, response: [planned, single] },
  ], async api => {
    await assert.rejects(api.createFromTemplate(fromTemplate), { status: 422 });
    assert.deepEqual(await api.createFromTemplate(fromTemplate), planned);
    assert.deepEqual(await api.create(draft), single);
    const results = workoutsByDay(await api.list({ status: 'planned' }));
    assert.deepEqual(results.get(localDay(new Date(planned.scheduled_at))), [planned, single]);
  });
});

test('schedules saved templates with zero repetitions or an empty planned set', async () => {
  const cases: WorkoutTemplate[] = [0, null].map((repetitions, index) => ({
    id: `template-${index}`, user_id: 'u', name: 'Интервалы', created_at: workout.created_at,
    updated_at: workout.created_at, exercises: [
      { id: 'entry', exercise_id: 'catalog', position: 0, sets: [
        { id: 'set', set_number: 1, repetitions, duration_seconds: null, weight_kg: null },
      ] },
    ],
  }));
  await scenario([
    { method: 'GET', path: '/workout-templates/', response: cases },
    ...cases.map(template => ({
      method: 'POST', path: '/workouts/from-template', status: 201,
      body: { template_id: template.id, scheduled_at: workout.scheduled_at }, response: workout,
    })),
  ], async api => {
    for (const template of await api.listTemplates()) {
      assert.deepEqual(await api.createFromTemplate({ template_id: template.id, scheduled_at: workout.scheduled_at }), workout);
    }
  });
});

test('pairs plan and fact by set number while retaining missing, extra and draft rows', () => {
  const values = { repetitions: null, duration_seconds: 30, weight_kg: null };
  const first = { id: 'plan-first', set_number: 1, ...values };
  const third = { id: 'plan-third', set_number: 3, ...values };
  const thirdFact = { id: 'fact-third', set_number: 3, ...values, duration_seconds: 25 };
  const extra = { id: 'fact-extra', set_number: 5, ...values };
  assert.deepEqual(exerciseSetRows([third, first], [], []).map(row => row.fact), [undefined, undefined]);
  assert.deepEqual(exerciseSetRows([third, first], [extra, thirdFact], [1, 4]), [
    { number: 1, plan: first, fact: undefined },
    { number: 3, plan: third, fact: thirdFact },
    { number: 4, plan: undefined, fact: undefined },
    { number: 5, plan: undefined, fact: extra },
  ]);
  assert.equal(exerciseSetRows([third], [thirdFact], [3]).length, 1);
});

test('saves only fact on the set API and reloads the independent plan and result through detail', async () => {
  const plan = { id: 'plan', set_number: 3, repetitions: null, duration_seconds: 50, weight_kg: '2.50' };
  const draft = setPayload('time', 3, '42', '');
  const fact = { id: 'fact', set_number: 3, repetitions: null, duration_seconds: 42, weight_kg: null };
  const response = { ...workoutDetail, exercises: [{
    id: 'item', exercise_id: 'catalog', position: 0, notes: null, planned_sets: [plan], sets: [fact],
  }] };
  await scenario([
    { method: 'POST', path: setsPath, body: draft, status: 422 },
    { method: 'POST', path: setsPath, body: draft, status: 201, response: { ...fact, workout_exercise_id: 'item' } },
    { method: 'GET', path: '/workouts/w/detail', response },
    { method: 'GET', path: '/exercises/catalog', response: exercise },
  ], async api => {
    await assert.rejects(api.addSet('w', 'item', draft), { status: 422 });
    await api.addSet('w', 'item', draft);
    const { exercises: [entry] } = await api.detail('w');
    assert.deepEqual(exerciseSetRows(entry.planned_sets, entry.sets, []), [{ number: 3, plan, fact }]);
  });
});

test('sends the connected student as user_id on both assignment requests', async () => {
  const assigned = { ...workout, user_id: 'student' };
  const draft = { name: assigned.name, scheduled_at: assigned.scheduled_at, user_id: assigned.user_id };
  const fromTemplate = { template_id: 'template', scheduled_at: assigned.scheduled_at, user_id: assigned.user_id };
  await scenario([
    { method: 'POST', path: '/workouts/from-template', body: fromTemplate, status: 409 },
    { method: 'POST', path: '/workouts/from-template', body: fromTemplate, status: 201, response: assigned },
    { method: 'POST', path: '/workouts/', body: draft, status: 201, response: assigned },
  ], async api => {
    await assert.rejects(api.createFromTemplate(fromTemplate), { status: 409 });
    assert.equal((await api.createFromTemplate(fromTemplate)).user_id, 'student');
    assert.equal((await api.create(draft)).user_id, 'student');
  });
});

test('manages an assignment through workout and exercise writes, preserving PATCH plan semantics', async () => {
  const metadata = { name: 'Обновлённый план', scheduled_at: workout.scheduled_at };
  const notes = { notes: 'Медленный темп', position: 1 };
  const replacement = { planned_sets: [{ set_number: 3, repetitions: 10, duration_seconds: null, weight_kg: null }] };
  await scenario([
    { method: 'PATCH', path: '/workouts/w', body: metadata, response: { ...workout, ...metadata } },
    { method: 'POST', path: itemsPath, body: { exercise_id: 'catalog' }, status: 201, response: item },
    { method: 'PATCH', path: itemsPath + 'item', body: notes, response: { ...item, ...notes } },
    { method: 'PATCH', path: itemsPath + 'item', body: replacement, response: item },
    { method: 'PATCH', path: itemsPath + 'item', body: { planned_sets: [] }, response: item },
    { method: 'DELETE', path: itemsPath + 'item', status: 204 },
    { method: 'DELETE', path: '/workouts/w', status: 409, response: { detail: 'Assignment has recorded results' } },
    { method: 'DELETE', path: '/workouts/w', status: 409, response: { detail: 'Only planned assignments can be changed' } },
    { method: 'DELETE', path: '/workouts/w', status: 204 },
  ], async api => {
    await api.update('w', metadata);
    await api.addItem('w', 'catalog');
    await api.updateItem('w', 'item', notes);
    await api.updateItem('w', 'item', replacement);
    await api.updateItem('w', 'item', { planned_sets: [] });
    await api.removeItem('w', 'item');
    await assert.rejects(api.remove('w'), { status: 409, conflict: 'recorded-results' });
    await assert.rejects(api.remove('w'), (error: unknown) =>
      error instanceof ApiError && error.status === 409 && error.conflict === undefined);
    await api.remove('w');
  });
});
