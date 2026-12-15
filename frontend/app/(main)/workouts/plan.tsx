import { useLocalSearchParams, useRouter } from 'expo-router';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import { localDay } from '../../../src/workouts/data';
import { WorkoutPlanner } from '../../../src/workouts/WorkoutPlanner';

export default function PlanWorkoutScreen() {
  const { date } = useLocalSearchParams<{ date?: string }>();
  const router = useRouter();
  const day = typeof date === 'string' ? date : undefined;
  return (
    <Screen>
      <Header title="Добавить тренировку" />
      <WorkoutPlanner key={day ?? 'today'} initialDay={day}
        back={{ href: { pathname: '/calendar', params: { date: day } }, label: 'К календарю' }}
        onCreated={workout =>
          router.replace({ pathname: '/calendar', params: { date: localDay(new Date(workout.scheduled_at)) } })} />
    </Screen>
  );
}
