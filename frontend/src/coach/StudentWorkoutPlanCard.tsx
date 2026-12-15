import { useState } from 'react';
import { View } from 'react-native';
import { ApiError } from '../api/client';
import { templateSetFields, templateSetPayload, type TemplateSetFields } from '../api/workoutPlanning';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { FormMessage } from '../components/FormMessage';
import { Input } from '../components/Input';
import { Typography } from '../components/Typography';
import type { TrainerWorkoutPlan, WorkoutExercisePlanPatch } from '../types/workout';
import { setSummary } from '../workouts/data';
import { ExercisePicker } from '../workouts/ExercisePicker';
import { useMutation, useWorkoutApi } from '../workouts/hooks';
import { PlanSetInputs } from '../workouts/PlanSetInputs';
import { ConfirmAction, dateLabel, WorkoutForm, workoutStyles } from '../workouts/ui';

type PlanExercise = TrainerWorkoutPlan['exercises'][number];

export function StudentWorkoutPlanCard({ plan, names, editable, loading, reload }: {
  plan: TrainerWorkoutPlan; names: Record<string, string>; editable: boolean;
  loading: boolean; reload: () => Promise<void>;
}) {
  const api = useWorkoutApi();
  const mutation = useMutation();
  const [editing, setEditing] = useState<string>();
  const [catalog, setCatalog] = useState(false);
  const busy = loading || mutation.busy;

  async function change(action: () => Promise<unknown>, operation?: 'delete-plan' | 'delete-exercise' | 'exercise') {
    if (!editable || busy) return false;
    return mutation.run(async () => {
      try {
        await action();
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) {
          throw new Error('Назначение или связь с учеником больше недоступны.');
        }
        if (error instanceof ApiError && error.status === 409) {
          if (error.conflict === 'recorded-results') {
            throw new Error(operation === 'delete-exercise'
              ? 'Упражнение нельзя удалить, поскольку ученик уже записал результаты.'
              : 'Назначение нельзя удалить, поскольку ученик уже записал результаты.');
          }
          throw new Error(operation === 'exercise'
            ? 'Не удалось изменить упражнение. Проверь позицию и актуальность плана.'
            : 'Тренировка больше недоступна для изменения. Обнови список.');
        }
        throw error;
      }
      await reload();
    });
  }

  return (
    <Card style={workoutStyles.fields}>
      <Typography variant="section">{plan.name}</Typography>
      <Typography variant="caption" tone="muted">{dateLabel(plan.scheduled_at)}</Typography>
      {editable && <Typography variant="caption" tone="highlight">Назначено вами</Typography>}
      {editable && (
        <>
          <View style={workoutStyles.row}>
            <Button label="Переименовать или перенести" accessibilityLabel={`Изменить назначение: ${plan.name}`}
              disabled={busy} onPress={() => setEditing(editing === 'workout' ? undefined : 'workout')} />
            <Button label="Добавить упражнение" disabled={busy} onPress={() => setCatalog(true)} />
            <ConfirmAction label="Удалить назначение" question={`Удалить тренировку «${plan.name}»?`}
              disabled={busy} onConfirm={() => change(() => api.remove(plan.id), 'delete-plan')} />
          </View>
          {editing === 'workout' && <WorkoutForm initial={plan} busy={busy} onSave={async draft => {
            if (await change(() => api.update(plan.id, draft))) setEditing(undefined);
          }} />}
          {catalog && <ExercisePicker close={() => setCatalog(false)} add={async exerciseId => {
            await api.addItem(plan.id, exerciseId);
            await reload();
          }} />}
        </>
      )}
      <FormMessage message={mutation.error} />
      {plan.exercises.length === 0 && <Typography variant="caption" tone="muted">Упражнений пока нет.</Typography>}
      {[...plan.exercises].sort((a, b) => a.position - b.position).map(exercise => {
        const name = names[exercise.exercise_id] ?? 'Упражнение';
        return (
          <View key={exercise.id} style={workoutStyles.fields}>
            <Typography>{name}</Typography>
            {exercise.notes && <Typography variant="caption" tone="muted">{exercise.notes}</Typography>}
            <Typography variant="caption" tone="muted">
              {exercise.planned_sets.length ? 'Плановые подходы' : 'Плановые подходы не заданы.'}
            </Typography>
            {[...exercise.planned_sets].sort((a, b) => a.set_number - b.set_number).map(set => (
              <Typography key={set.id} variant="caption">
                {set.repetitions == null && set.duration_seconds == null && set.weight_kg == null
                  ? `${set.set_number}. Не заполнен` : setSummary(set)}
              </Typography>
            ))}
            {editable && (
              <View style={workoutStyles.row}>
                <Button label={editing === exercise.id ? 'Закрыть форму' : 'Изменить упражнение'}
                  accessibilityLabel={`Изменить упражнение: ${name}`} disabled={busy}
                  onPress={() => setEditing(editing === exercise.id ? undefined : exercise.id)} />
                <ConfirmAction label="Удалить упражнение" question={`Удалить упражнение «${name}»?`}
                  disabled={busy} onConfirm={() => change(() => api.removeItem(plan.id, exercise.id), 'delete-exercise')} />
              </View>
            )}
            {editable && editing === exercise.id && <PlannedExerciseForm exercise={exercise} busy={busy} save={async body => {
              if (await change(() => api.updateItem(plan.id, exercise.id, body), 'exercise')) setEditing(undefined);
            }} />}
          </View>
        );
      })}
    </Card>
  );
}

function PlannedExerciseForm({ exercise, busy, save }: {
  exercise: PlanExercise; busy: boolean; save: (body: WorkoutExercisePlanPatch) => void;
}) {
  const [position, setPosition] = useState(String(exercise.position + 1));
  const [notes, setNotes] = useState(exercise.notes ?? '');
  const [sets, setSets] = useState(() => [...exercise.planned_sets]
    .sort((a, b) => a.set_number - b.set_number)
    .map(set => ({ number: set.set_number, fields: templateSetFields(set) })));
  const [setsChanged, setSetsChanged] = useState(false);
  const [error, setError] = useState<string>();

  function submit() {
    setError(undefined);
    try {
      const value = Number(position.trim());
      if (!/^\d+$/.test(position.trim()) || value < 1 || value > 2_147_483_648) {
        throw new Error('Укажи позицию упражнения целым числом от 1.');
      }
      const body: WorkoutExercisePlanPatch = { position: value - 1, notes: notes.trim() || null };
      if (setsChanged) body.planned_sets = sets.map(set => ({
        set_number: set.number, ...templateSetPayload(set.fields),
      }));
      save(body);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Проверь значения упражнения.');
    }
  }

  function editSet(number: number, fields: TemplateSetFields) {
    setSetsChanged(true);
    setSets(previous => previous.map(set => set.number === number ? { number, fields } : set));
  }

  const next = (sets.at(-1)?.number ?? 0) + 1;
  return (
    <View style={workoutStyles.fields}>
      <Input label="Позиция упражнения" value={position} keyboardType="number-pad" onChangeText={setPosition} editable={!busy} />
      <Input label="Заметки" value={notes} onChangeText={setNotes} editable={!busy} />
      {sets.map(set => (
        <View key={set.number} style={workoutStyles.fields}>
          <Typography variant="caption">Плановый подход №{set.number}</Typography>
          <PlanSetInputs fields={set.fields} busy={busy} onChange={fields => editSet(set.number, fields)} />
          <View style={workoutStyles.row}>
            <Button label="Удалить плановый подход" accessibilityLabel={`Удалить плановый подход №${set.number}`}
              disabled={busy} onPress={() => {
                setSetsChanged(true);
                setSets(previous => previous.filter(item => item.number !== set.number));
              }} />
          </View>
        </View>
      ))}
      <FormMessage message={error} />
      <View style={workoutStyles.row}>
        <Button label="Добавить плановый подход" disabled={busy || next > 2_147_483_647} onPress={() => {
          setSetsChanged(true);
          setSets(previous => {
            const number = (previous.at(-1)?.number ?? 0) + 1;
            return number > 2_147_483_647 ? previous : [...previous, { number, fields: templateSetFields() }];
          });
        }} />
        <Button label="Сохранить упражнение" variant="primary" disabled={busy} onPress={submit} />
      </View>
    </View>
  );
}
