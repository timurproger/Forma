import { useLocalSearchParams } from 'expo-router';
import { useCallback, useState } from 'react';
import { View } from 'react-native';
import { workoutLibrary } from '../../../src/api/workoutPlanning';
import { Button } from '../../../src/components/Button';
import { Card } from '../../../src/components/Card';
import { ChoiceField } from '../../../src/components/ChoiceField';
import { EmptyState } from '../../../src/components/EmptyState';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import { Typography } from '../../../src/components/Typography';
import { useMutation, useResource, useWorkoutApi } from '../../../src/workouts/hooks';
import { ConfirmAction, newWorkoutLink, ResourceStatus, templateDraftLink, WorkoutRow, workoutStyles } from '../../../src/workouts/ui';
import { FormMessage } from '../../../src/components/FormMessage';

const views = [
  { value: 'library', label: 'Мои тренировки' },
  { value: 'planned', label: 'Запланировано' },
  { value: 'history', label: 'История' },
] as const;
type WorkoutView = typeof views[number]['value'];

export default function WorkoutsScreen() {
  const { view, date } = useLocalSearchParams<{ view?: string; date?: string }>();
  const initial = view === 'history' || view === 'planned' ? view : 'library';
  return <Workouts key={`${initial}-${date ?? ''}`} initial={initial} day={date} />;
}

function Workouts({ initial, day }: { initial: WorkoutView; day?: string }) {
  const [view, setView] = useState(initial);
  return (
    <Screen>
      <Header title="Тренировки" />
      <View style={workoutStyles.stack}>
        <ChoiceField<WorkoutView> label="Раздел" options={views} value={view} onChange={setView} />
        {view === 'library' && (day ? (
          <Card style={workoutStyles.fields}>
            <EmptyState title="Библиотека пока недоступна" message={workoutLibrary.reason} />
            <View style={workoutStyles.row}>
              <Button href={templateDraftLink(day)} label="Создать шаблон" variant="primary" />
              <Button href={newWorkoutLink(day)} label="Создать разовую тренировку" />
            </View>
          </Card>
        ) : <Library />)}
        {view === 'planned' && <ScheduledWorkouts />}
        {view === 'history' && <History />}
      </View>
    </Screen>
  );
}

function Library() {
  const api = useWorkoutApi();
  const { data, error, loading, reload } = useResource(api.listTemplates);
  const mutation = useMutation();
  return (
    <>
      <View style={workoutStyles.row}>
        <Button href={templateDraftLink()} label="Создать шаблон" variant="primary" />
        <Button href={newWorkoutLink()} label="Создать разовую тренировку" />
      </View>
      <ResourceStatus loading={loading} error={error} reload={reload} />
      <FormMessage message={mutation.error} />
      {!loading && !error && data?.length === 0 && (
        <EmptyState title="Библиотека пуста" message="Создай шаблон с упражнениями и плановыми подходами." />
      )}
      {data?.map(template => (
        <Card key={template.id} style={workoutStyles.fields}>
          <Typography variant="section">{template.name}</Typography>
          <Typography variant="caption" tone="muted">
            Упражнений: {template.exercises.length} · Подходов: {
              template.exercises.reduce((total, item) => total + item.sets.length, 0)
            }
          </Typography>
          <View style={workoutStyles.row}>
            <Button href={{ pathname: '/workouts/template', params: { id: template.id } }} label="Открыть"
              accessibilityLabel={`Открыть шаблон: ${template.name}`} disabled={mutation.busy} />
            <ConfirmAction label="Удалить шаблон" question={`Удалить шаблон «${template.name}»?`}
              disabled={mutation.busy || loading} onConfirm={() => mutation.run(async () => {
                await api.removeTemplate(template.id);
                await reload();
              })} />
          </View>
        </Card>
      ))}
    </>
  );
}

function ScheduledWorkouts() {
  const [cancelled, setCancelled] = useState(false);
  const api = useWorkoutApi();
  const load = useCallback(() => api.list({ status: cancelled ? 'cancelled' : 'planned' }), [api, cancelled]);
  const { data, error, loading, reload } = useResource(load);
  return (
    <>
      <View style={workoutStyles.row}>
        <Button href={newWorkoutLink()} label="Создать разовую тренировку" variant="primary" />
        <Button label={cancelled ? 'Показать запланированные' : 'Показать отменённые'}
          onPress={() => setCancelled(!cancelled)} />
        <Button label="Обновить список" onPress={reload} disabled={loading} />
      </View>
      <ResourceStatus loading={loading} error={error} reload={reload} />
      {data?.length === 0 && !error && (
        <EmptyState title={cancelled ? 'Отменённых тренировок нет' : 'Тренировок пока нет'}
          message={cancelled ? 'Здесь появятся отменённые тренировки.' : 'Запланируй тренировку на удобную дату.'} />
      )}
      {data?.map(workout => <WorkoutRow key={workout.id} workout={workout} />)}
    </>
  );
}

function History() {
  const api = useWorkoutApi();
  const { data, error, loading, reload } = useResource(api.history);
  return (
    <>
      <View style={workoutStyles.row}>
        <Button label="Обновить историю" onPress={reload} disabled={loading} />
      </View>
      <ResourceStatus loading={loading} error={error} reload={reload} />
      {data?.length === 0 && !error && (
        <EmptyState title="История пока пуста" message="Заверши тренировку, чтобы увидеть её здесь." />
      )}
      {data?.map(({ workout, exerciseCount }) => (
        <WorkoutRow key={workout.id} workout={workout} exerciseCount={exerciseCount}
          date={workout.completed_at ?? undefined} />
      ))}
      {data?.some(({ workout }) => !workout.completed_at) && (
        <Typography variant="caption" tone="muted">Если дата завершения отсутствует, показана запланированная дата.</Typography>
      )}
    </>
  );
}
