import { useLocalSearchParams, useRouter } from 'expo-router';
import { View } from 'react-native';
import { Button } from '../../../src/components/Button';
import { FormMessage } from '../../../src/components/FormMessage';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import { useMutation, useWorkoutApi } from '../../../src/workouts/hooks';
import { WorkoutForm, workoutLink, workoutStyles } from '../../../src/workouts/ui';

export default function NewWorkoutScreen() {
  const { date } = useLocalSearchParams<{ date?: string }>();
  const router = useRouter();
  const api = useWorkoutApi();
  const { busy, error, run } = useMutation();

  return (
    <Screen>
      <Header title="Разовая тренировка" />
      <View style={workoutStyles.stack}>
        <WorkoutForm day={date} busy={busy} onSave={draft => void run(async () => {
          const created = await api.create(draft);
          router.replace(workoutLink(created.id));
        })} />
        <FormMessage message={error} />
        <Button href="/workouts" label="К списку тренировок" disabled={busy} />
      </View>
    </Screen>
  );
}
