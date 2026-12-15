import assert from 'node:assert/strict';
import test from 'node:test';
import { ApiClient, ApiError } from '../src/api/client.ts';
import { coachApi, type Invitation, type InvitationAction, type TrainerConnection } from '../src/api/coach.ts';
import { createInvitationResponder } from '../src/coach/actions.ts';
import { isProfileUsername, profileHref, profileUrl } from '../src/coach/profileLinks.ts';

const date = '2026-12-08T10:00:00Z';
const coach = { id: 'trainer-1', username: 'CoachAnna', role: 'trainer', level: 'advanced' } as const;
const pending: Invitation = {
  id: 'invite-1', trainer_id: coach.id, student_id: 'student-1',
  status: 'PENDING', created_at: date, responded_at: null,
};
const connection = { id: 'connection-1', created_at: date, user: coach };

async function authenticated(transport: typeof fetch) {
  const api = new ApiClient('http://127.0.0.1:8000', {
    async read() { return null; }, async write() {}, async remove() {},
  }, transport);
  await api.startSession({ access_token: 'access', refresh_token: 'refresh', token_type: 'bearer' });
  return coachApi(api);
}

test('loads pending invitations, resolves the public username once per trainer and loads multiple connections', async () => {
  const calls: string[] = [];
  const api = await authenticated(async (url, init) => {
    const path = new URL(String(url)).pathname;
    calls.push(path);
    assert.equal(init?.method, 'GET');
    assert.equal(new Headers(init?.headers).get('Authorization'), 'Bearer access');
    switch (path) {
      case '/api/users/me/invitations': return Response.json([
        pending,
        { ...pending, id: 'invite-2' },
        { ...pending, id: 'closed', trainer_id: 'closed-trainer', status: 'DECLINED' },
      ]);
      case '/api/users/trainer-1': return Response.json(coach);
      case '/api/users/me/trainers': return Response.json([
        connection,
        { ...connection, id: 'connection-2', user: { ...coach, id: 'trainer-2', username: 'CoachMax' } },
      ]);
      default: throw new Error('Unexpected request: ' + path);
    }
  });
  const invitations = await api.pendingInvitations();
  assert.deepEqual(invitations.map(row => [row.id, row.trainer?.username]), [
    ['invite-1', 'CoachAnna'], ['invite-2', 'CoachAnna'],
  ]);
  assert.deepEqual((await api.trainers()).map(row => row.user.username), ['CoachAnna', 'CoachMax']);
  assert.deepEqual(calls, ['/api/users/me/invitations', '/api/users/trainer-1', '/api/users/me/trainers']);
});

test('empty coach data needs no public profile lookups', async () => {
  const paths: string[] = [];
  const api = await authenticated(async url => {
    paths.push(new URL(String(url)).pathname);
    return Response.json([]);
  });
  assert.deepEqual(await api.pendingInvitations(), []);
  assert.deepEqual(await api.trainers(), []);
  assert.deepEqual(paths, ['/api/users/me/invitations', '/api/users/me/trainers']);
});

test('a missing public profile leaves a pending invitation actionable', async () => {
  const api = await authenticated(async url => new URL(String(url)).pathname === '/api/users/me/invitations'
    ? Response.json([pending])
    : Response.json({ detail: 'User not found' }, { status: 404 }));
  assert.deepEqual(await api.pendingInvitations(), [{ ...pending, trainer: null }]);
});

for (const action of ['accept', 'decline'] as const) {
  test(`${action} posts once, confirms the response and reloads the required lists`, async () => {
    let release!: () => void;
    const wait = new Promise<void>(resolve => { release = resolve; });
    const paths: string[] = [];
    const confirmed: [string, InvitationAction][] = [];
    const states: object[] = [];
    let newInvitations: Invitation[] | undefined;
    let newTrainers: TrainerConnection[] | undefined;
    const api = await authenticated(async (url, init) => {
      const path = new URL(String(url)).pathname;
      paths.push(path);
      assert.equal(new Headers(init?.headers).get('Authorization'), 'Bearer access');
      if (path === `/api/users/me/invitations/${pending.id}/${action}`) {
        assert.equal(init?.method, 'POST');
        assert.equal(init?.body, undefined);
        await wait;
        return Response.json({ ...pending, status: action === 'accept' ? 'ACCEPTED' : 'DECLINED', responded_at: date });
      }
      assert.equal(init?.method, 'GET');
      return Response.json(path === '/api/users/me/trainers' ? [connection] : []);
    });
    const respond = createInvitationResponder({
      respond: api.respond,
      async reloadInvitations() { newInvitations = await api.pendingInvitations(); },
      async reloadTrainers() { newTrainers = await api.trainers(); },
      onConfirmed: (id, value) => confirmed.push([id, value]),
      onState: (_id, state) => states.push(state),
    });
    const first = respond(pending.id, action);
    await respond(pending.id, action === 'accept' ? 'decline' : 'accept');
    assert.deepEqual(states, [{ busy: true }]);
    assert.deepEqual(confirmed, []);
    release();
    await first;
    await respond(pending.id, action);
    assert.deepEqual(paths, [
      `/api/users/me/invitations/${pending.id}/${action}`, '/api/users/me/invitations',
      ...(action === 'accept' ? ['/api/users/me/trainers'] : []),
    ]);
    assert.deepEqual(confirmed, [[pending.id, action]]);
    assert.deepEqual(states, [{ busy: true }, {}]);
    assert.deepEqual(newInvitations, []);
    assert.deepEqual(newTrainers, action === 'accept' ? [connection] : undefined);
  });
}

test('401, 403, 404, 409 and network failures preserve the invitation and release the lock for retry', async () => {
  const failures = [
    [new ApiError(401, ''), /Сессия истекла/],
    [new ApiError(403, ''), /нет доступа/],
    [new ApiError(404, ''), /больше недоступно/],
    [new ApiError(409, ''), /Обнови список/],
    [new ApiError(null, 'Не удалось связаться с сервером.'), /Не удалось связаться/],
  ] as const;
  for (const [failure, expected] of failures) {
    let attempts = 0;
    let confirmations = 0;
    let reloads = 0;
    const errors: string[] = [];
    const respond = createInvitationResponder({
      async respond() {
        if (++attempts === 1) throw failure;
        return { ...pending, status: 'DECLINED' };
      },
      async reloadInvitations() { reloads++; },
      async reloadTrainers() { assert.fail('Declining should not reload trainers'); },
      onConfirmed: () => { confirmations++; },
      onState: (_id, state) => { if (state.error) errors.push(state.error); },
    });
    await respond(pending.id, 'decline');
    assert.match(errors[0], expected);
    assert.equal(confirmations, 0);
    assert.equal(reloads, 0);
    await respond(pending.id, 'decline');
    assert.equal(confirmations, 1);
    assert.equal(reloads, 1);
  }
});

test('looks up a public profile by encoded username and keeps only public fields', async () => {
  const calls: string[] = [];
  const user = { id: 'student', username: 'Иван Student', role: 'student', level: 'beginner' };
  const api = await authenticated(async (url, init) => {
    const path = new URL(String(url)).pathname;
    calls.push(path);
    assert.equal(new Headers(init?.headers).get('Authorization'), 'Bearer access');
    return path.endsWith('/missing')
      ? Response.json({ detail: 'User not found' }, { status: 404 })
      : Response.json({ ...user, email: 'private@example.test', access_token: 'private' });
  });
  assert.deepEqual(await api.profile(user.username), user);
  await assert.rejects(api.profile('missing'), { status: 404 });
  assert.deepEqual(calls, [
    '/api/users/by-username/%D0%98%D0%B2%D0%B0%D0%BD%20Student', '/api/users/by-username/missing',
  ]);
});

test('sends and cancels trainer invitations and reloads statuses and public student names', async () => {
  const user = { ...coach, id: pending.student_id, role: 'student', username: 'StudentOne' };
  const calls: string[] = [];
  let invitation: Invitation | undefined;
  const api = await authenticated(async (url, init) => {
    const path = new URL(String(url)).pathname;
    calls.push(`${init?.method} ${path}`);
    assert.equal(new Headers(init?.headers).get('Authorization'), 'Bearer access');
    if (path === '/api/trainer/students') return Response.json([{ ...connection, user }]);
    if (path === `/api/users/${user.id}`) return Response.json(user);
    if (path === '/api/trainer/invitations' && init?.method === 'POST') {
      assert.deepEqual(JSON.parse(String(init.body)), { student_id: user.id });
      if (invitation?.status === 'PENDING') return Response.json({ detail: 'Conflict' }, { status: 409 });
      invitation = pending;
      return Response.json(invitation, { status: 201 });
    }
    if (path === `/api/trainer/invitations/${pending.id}` && init?.method === 'DELETE') {
      invitation = { ...pending, status: 'CANCELLED', responded_at: date };
      return Response.json(invitation);
    }
    assert.equal(path, '/api/trainer/invitations');
    return Response.json(invitation ? [invitation] : []);
  });
  assert.deepEqual(await api.outgoing(), []);
  assert.equal((await api.send(user.id)).status, 'PENDING');
  await assert.rejects(api.send(user.id), { status: 409 });
  assert.deepEqual(await api.outgoingWithProfiles(), [{ ...pending, student: user }]);
  assert.equal((await api.cancel(pending.id)).status, 'CANCELLED');
  assert.equal((await api.outgoingWithProfiles())[0].status, 'CANCELLED');
  assert.deepEqual(await api.students(), [{ ...connection, user }]);
  assert.deepEqual(calls, [
    'GET /api/trainer/invitations', 'POST /api/trainer/invitations', 'POST /api/trainer/invitations',
    'GET /api/trainer/invitations', 'GET /api/users/student-1', 'DELETE /api/trainer/invitations/invite-1',
    'GET /api/trainer/invitations', 'GET /api/users/student-1', 'GET /api/trainer/students',
  ]);
});

test('profile links encode usernames and login return accepts only a profile segment', () => {
  const username = 'Иван Smith?';
  assert.equal(isProfileUsername(username), true);
  assert.deepEqual(profileHref(username), { pathname: '/users/[username]', params: { username } });
  assert.equal(profileUrl(username), 'https://forma.oryvanta.xyz/users/%D0%98%D0%B2%D0%B0%D0%BD%20Smith%3F');
  for (const invalid of ['https://elsewhere.test', '../profile', '..', 'a\\b', '', ['user']]) {
    assert.equal(isProfileUsername(invalid), false);
  }
});

test('loads student plans through the trainer endpoint and rejects access after disconnection', async () => {
  const plan = {
    id: 'plan', user_id: 'student', created_by_id: 'trainer-1', template_id: 'template',
    name: 'Интервалы', scheduled_at: date, status: 'planned',
    exercises: [{ id: 'item', exercise_id: 'exercise', position: 0, notes: null,
      planned_sets: [{ id: 'plan-set', set_number: 1, duration_seconds: 45, repetitions: null, weight_kg: null }],
    }],
  };
  let connected = true;
  const api = await authenticated(async (url, init) => {
    assert.equal(url, 'http://127.0.0.1:8000/api/trainer/students/student/workouts');
    assert.equal(init?.method, 'GET');
    assert.equal(new Headers(init?.headers).get('Authorization'), 'Bearer access');
    return connected ? Response.json([plan]) : Response.json({}, { status: 404 });
  });
  assert.deepEqual(await api.studentWorkoutPlans('student'), [plan]);
  connected = false;
  await assert.rejects(api.studentWorkoutPlans('student'), { status: 404 });
});
