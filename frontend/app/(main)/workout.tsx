import { useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useEffect, useRef, useState, type ComponentRef } from 'react';
import { View, type ScrollView } from 'react-native';
import { Button } from '../../src/components/Button';
import { Card } from '../../src/components/Card';
import { EmptyState } from '../../src/components/EmptyState';
import { FormMessage } from '../../src/components/FormMessage';
import { Header } from '../../src/components/Header';
import { Screen } from '../../src/components/Screen';
import { Typography } from '../../src/components/Typography';
import { starterExercises } from '../../src/workouts/catalog';
import { ExerciseDiagram } from '../../src/workouts/ExerciseDiagram';
import { isEditable, measurementLabels, reorderSteps, statusLabels, workoutDetailSection } from '../../src/workouts/data';
import { ExercisePicker } from '../../src/workouts/ExercisePicker';
import { ExerciseSets } from '../../src/workouts/ExerciseSets';
import { useMutation, useResource, useWorkoutApi } from '../../src/workouts/hooks';
import { starterSetDrafts, writeSetDrafts } from '../../src/workouts/setDraftStorage';
import type { MeasurementType } from '../../src/types/workout';
import { ConfirmAction, dateLabel, historyLink, ResourceStatus, WorkoutForm, workoutStyles } from '../../src/workouts/ui';

export default function WorkoutScreen() {
  const { id } = useLocalSearchParams<{ id?: string }>();
  return id && /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(id) ? <Editor key={id} id={id} /> : (
    <Screen>
      <Header title="Тренировка" />
      <FormMessage message="Укажи корректный идентификатор тренировки." />
      <Button href="/workouts" label="К списку тренировок" />
    </Screen>
  );
}

function Editor({ id }: { id: string }) {
  const router = useRouter();
  const api = useWorkoutApi();
  const load = useCallback(() => api.detail(id), [api, id]);
  const { data, error, loading, reload } = useResource(load);
  const mutation = useMutation();
  const [editing, setEditing] = useState(false);
  const [catalog, setCatalog] = useState(false);
  const [openSetFor, setOpenSetFor] = useState<{ id: string; type: MeasurementType }>();
  const scroll = useRef<ComponentRef<typeof ScrollView>>(null);

  useEffect(() => {
    if (catalog || !openSetFor || !data?.exercises.some(entry => entry.id === openSetFor.id)) return;
    const frame = requestAnimationFrame(() => {
      scroll.current?.scrollToEnd({ animated: true });
      setOpenSetFor(undefined);
    });
    return () => cancelAnimationFrame(frame);
  }, [catalog, data, openSetFor]);
  const locked = loading || !!error || mutation.busy;
  const editable = !!data && isEditable(data.workout);

  async function change(action: () => Promise<unknown>) {
    return mutation.run(async () => {
      try {
        await action();
      } finally {
        await reload();
      }
    });
  }

  return (
    <Screen scrollRef={scroll}>
      <Header title="Тренировка" />
      <View style={workoutStyles.stack}>
        <View style={workoutStyles.row}>
          <Button href={data?.workout.status === 'completed' ? historyLink : { pathname: '/workouts', params: { view: 'planned' } }}
            label={data?.workout.status === 'completed' ? 'К истории' : 'К списку тренировок'} disabled={mutation.busy} />
        </View>
        <ResourceStatus loading={loading && !mutation.busy} error={error} reload={reload} />
        <FormMessage message={mutation.error} />
        {data && (
          <>
            <Card style={workoutStyles.fields}>
              <Typography variant="heading">{data.workout.name}</Typography>
              <Typography>{dateLabel(data.workout.scheduled_at)} · {statusLabels[data.workout.status]}</Typography>
              {data.workout.completed_at && (
                <Typography variant="caption" tone="muted">Завершена {dateLabel(data.workout.completed_at)}</Typography>
              )}
              {editable ? (
                <View style={workoutStyles.row}>
                  <Button label={editing ? 'Закрыть редактирование' : 'Изменить тренировку'}
                    disabled={locked} onPress={() => setEditing(!editing)} />
                  <Button label="Завершить тренировку" variant="primary" disabled={locked}
                    onPress={() => void change(() => api.complete(id))} />
                  <ConfirmAction label="Отменить тренировку" question="Перевести тренировку в статус «Отменена»?"
                    disabled={locked} onConfirm={() => change(() => api.update(id, { status: 'cancelled' }))} />
                  <ConfirmAction label="Удалить тренировку" question="Удалить тренировку вместе с упражнениями и подходами?"
                    disabled={locked} onConfirm={() => mutation.run(async () => {
                      await api.remove(id);
                      router.replace('/workouts');
                    })} />
                </View>
              ) : <Typography variant="caption" tone="muted">Только просмотр</Typography>}
            </Card>
            {editable && editing && (
              <WorkoutForm initial={data.workout} busy={locked} onSave={async draft => {
                if (await change(() => api.update(id, draft))) setEditing(false);
              }} />
            )}
            <View style={workoutStyles.row}>
              <Typography variant="section" accessibilityRole="header">{workoutDetailSection(data.workout)}</Typography>
              {editable && !catalog && <Button label="Добавить упражнение" variant="primary"
                disabled={locked} onPress={() => setCatalog(true)} />}
            </View>
            {data.workout.status === 'completed' && (
              <Typography variant="caption" tone="muted">Сервер хранит один набор подходов. Здесь показаны значения, записанные к моменту завершения.</Typography>
            )}
            {editable && catalog && (
              <ExercisePicker close={() => setCatalog(false)} add={async (exerciseId, type) => {
                const item = await api.addItem(id, exerciseId);
                setOpenSetFor({ id: item.id, type });
                await writeSetDrafts(item.id, starterSetDrafts(type)).catch(() => undefined);
                await reload();
              }} />
            )}
            {data.exercises.length === 0 && (
              <Card><EmptyState title="В тренировке пока нет упражнений"
                message={editable ? 'Выбери упражнение из каталога.' : 'Упражнения не были добавлены.'} /></Card>
            )}
            {data.exercises.map((entry, index) => (
              <Card key={entry.id} style={workoutStyles.fields}>
                <View style={workoutStyles.row}>
                  <ExerciseDiagram slug={starterExercises.find(exercise => exercise.name === entry.exercise.name)?.slug} />
                  <Typography variant="section" style={workoutStyles.content}>{index + 1}. {entry.exercise.name}</Typography>
                </View>
                <Typography variant="caption" tone="muted">
                  {entry.exercise.muscle_group} · По умолчанию: {measurementLabels[entry.exercise.measurement_type]}
                </Typography>
                {entry.notes && <Typography>{entry.notes}</Typography>}
                {editable && (
                  <View style={workoutStyles.row}>
                    {([-1, 1] as const).map(direction => (
                      <Button key={direction} label={direction === -1 ? 'Выше' : 'Ниже'}
                        accessibilityLabel={`${direction === -1 ? 'Выше' : 'Ниже'}: ${entry.exercise.name}`}
                        disabled={locked || !data.exercises[index + direction]}
                        onPress={() => void change(async () => {
                          for (const step of reorderSteps(data.exercises, index, direction)) {
                            await api.moveItem(id, step.id, step.position);
                          }
                        })} />
                    ))}
                    <ConfirmAction label="Удалить упражнение" question="Удалить это упражнение и его подходы?"
                      disabled={locked} onConfirm={() => change(() => api.removeItem(id, entry.id))} />
                  </View>
                )}
                <ExerciseSets entry={entry} editable={editable} busy={locked}
                  initialDraftType={openSetFor?.id === entry.id ? openSetFor.type : undefined}
                  save={(payload, setId) => change(() => setId
                    ? api.updateSet(id, entry.id, setId, payload)
                    : api.addSet(id, entry.id, payload))}
                  remove={setId => change(() => api.removeSet(id, entry.id, setId))} />
              </Card>
            ))}
          </>
        )}
      </View>
    </Screen>
  );
}
