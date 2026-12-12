import { useLocalSearchParams } from 'expo-router';
import { View } from 'react-native';
import { workoutLibrary } from '../../../src/api/workoutPlanning';
import { Button } from '../../../src/components/Button';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import { TemplateDraft } from '../../../src/workouts/TemplateDraft';
import { planWorkoutLink, workoutStyles } from '../../../src/workouts/ui';

export default function WorkoutTemplateScreen() {
  const { date } = useLocalSearchParams<{ date?: string }>();
  return (
    <Screen>
      <Header title="Новый шаблон тренировки" />
      <View style={workoutStyles.stack}>
        <TemplateDraft key={date ?? 'library'} feature={workoutLibrary} day={date} scheduling={!!date} />
        <View style={workoutStyles.row}>
          <Button href={date ? planWorkoutLink(date) : '/workouts'} label={date ? 'К планированию' : 'К библиотеке'} />
        </View>
      </View>
    </Screen>
  );
}
