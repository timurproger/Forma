import assert from 'node:assert/strict';
import test from 'node:test';
import { canManageStudentPlan, connectedStudent, workoutLibrary } from '../src/api/workoutPlanning.ts';
import { setSummary, workoutDetailSection } from '../src/workouts/data.ts';
import type { TrainerConnection } from '../src/api/coach.ts';
import type { TrainerWorkoutPlan, Workout } from '../src/types/workout.ts';

test('only a trainer with a matching current connection can open student assignment UI', () => {
  const student = { id: 'student', username: 'student', role: 'student', level: 'beginner' } as const;
  const connections: TrainerConnection[] = [{ id: 'connection', created_at: '', user: student }];
  assert.equal(connectedStudent('trainer', connections, student.id), student);
  assert.equal(connectedStudent('student', connections, student.id), undefined);
  assert.equal(connectedStudent('trainer', connections, 'other'), undefined);
  assert.equal(connectedStudent('trainer', [], student.id), undefined);
  assert.equal(workoutLibrary.available, false);
});

test('completed workouts show recorded set values without implying a separate historical plan', () => {
  const planned: Workout = {
    id: 'workout', user_id: 'user', name: 'Интервалы', scheduled_at: '2026-12-10T18:00:00Z',
    created_at: '2026-12-09T18:00:00Z', completed_at: null, status: 'planned',
  };
  assert.equal(workoutDetailSection(planned), 'Упражнения');
  assert.equal(workoutDetailSection({ ...planned, status: 'completed' }), 'Записанные результаты');
  assert.equal(setSummary({ set_number: 1, duration_seconds: 45, repetitions: null, weight_kg: null }), '1. 45 сек.');
  assert.equal(setSummary({ set_number: 2, duration_seconds: null, repetitions: 12, weight_kg: '20.5' }), '2. 12 повт. · 20.5 кг');
});

test('management requires a planned assignment created by the current trainer for this student', () => {
  const plan: TrainerWorkoutPlan = {
    id: 'workout', user_id: 'student', created_by_id: 'trainer', template_id: null,
    name: 'План', scheduled_at: '2026-12-10T18:00:00Z', status: 'planned', exercises: [],
  };
  assert.equal(canManageStudentPlan(plan, 'trainer', 'student'), true);
  assert.equal(canManageStudentPlan({ ...plan, created_by_id: 'student' }, 'trainer', 'student'), false);
  assert.equal(canManageStudentPlan(plan, 'other-trainer', 'student'), false);
  assert.equal(canManageStudentPlan(plan, 'trainer', 'other-student'), false);
  assert.equal(canManageStudentPlan({ ...plan, status: 'completed' }, 'trainer', 'student'), false);
  assert.equal(canManageStudentPlan({ ...plan, status: 'cancelled' }, 'trainer', 'student'), false);
});
