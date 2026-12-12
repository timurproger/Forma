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
import { useResource, useWorkoutApi } from '../../../src/workouts/hooks';
import { newWorkoutLink, ResourceStatus, templateDraftLink, WorkoutRow, workoutStyles } from '../../../src/workouts/ui';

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
        {view === 'library' && (
          <Card style={workoutStyles.fields}>
            <EmptyState title="Библиотека пока недоступна" message={workoutLibrary.reason} />
            <View style={workoutStyles.row}>
              <Button href={templateDraftLink(day)} label="Создать шаблон" variant="primary" />
              <Button href={newWorkoutLink(day)} label="Создать разовую тренировку" />
            </View>
          </Card>
        )}
        {view === 'planned' && <ScheduledWorkouts />}
        {view === 'history' && <History />}
      </View>
    </Screen>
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
