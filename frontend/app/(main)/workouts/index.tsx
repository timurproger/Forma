import { useCallback, useState } from 'react';
import { View } from 'react-native';
import { Button } from '../../../src/components/Button';
import { Card } from '../../../src/components/Card';
import { EmptyState } from '../../../src/components/EmptyState';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import type { WorkoutStatus } from '../../../src/types/workout';
import { statusLabels } from '../../../src/workouts/data';
import { useResource, useWorkoutApi } from '../../../src/workouts/hooks';
import { newWorkoutLink, ResourceStatus, WorkoutRow, workoutStyles } from '../../../src/workouts/ui';

const statuses = Object.keys(statusLabels) as WorkoutStatus[];

export default function WorkoutsScreen() {
  const api = useWorkoutApi();
  const [status, setStatus] = useState<WorkoutStatus>();
  const load = useCallback(() => api.list({ status }), [api, status]);
  const { data, error, loading, reload } = useResource(load);

  return (
    <Screen refreshing={loading && !!data} onRefresh={reload}>
      <Header title="Мои тренировки" />
      <View style={workoutStyles.stack}>
        <View style={workoutStyles.row}>
          <Button href={newWorkoutLink()} label="Создать тренировку" variant="primary" />
          <Button label="Обновить список" onPress={reload} disabled={loading} />
        </View>
        <View style={workoutStyles.row}>
          <Button label="Все" variant={!status ? 'primary' : 'secondary'} onPress={() => setStatus(undefined)} />
          {statuses.map(value => (
            <Button key={value} label={statusLabels[value]} variant={status === value ? 'primary' : 'secondary'}
              onPress={() => setStatus(value)} />
          ))}
        </View>
        <ResourceStatus loading={loading && !data} error={error} reload={reload} />
        {data?.length === 0 && !error && (
          <Card><EmptyState title="Тренировок пока нет" message="Создай тренировку или выбери другой статус." /></Card>
        )}
        {data?.map(workout => <WorkoutRow key={workout.id} workout={workout} />)}
      </View>
    </Screen>
  );
}
