import { useLocalSearchParams } from 'expo-router';
import { View } from 'react-native';
import { workoutLibrary } from '../../../src/api/workoutPlanning';
import { Button } from '../../../src/components/Button';
import { Card } from '../../../src/components/Card';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import { Typography } from '../../../src/components/Typography';
import { newWorkoutLink, templateDraftLink, workoutStyles } from '../../../src/workouts/ui';

export default function PlanWorkoutScreen() {
  const { date } = useLocalSearchParams<{ date?: string }>();
  return (
    <Screen>
      <Header title="Добавить тренировку" />
      <View style={workoutStyles.stack}>
        <Card style={workoutStyles.fields}>
          <Button href={{ pathname: '/workouts', params: { date } }} label="Выбрать готовую тренировку" />
          <Button href={templateDraftLink(date)} label="Создать новую тренировку" />
          <Typography variant="caption" tone="muted">{workoutLibrary.reason}</Typography>
        </Card>
        <Card style={workoutStyles.fields}>
          <Button href={newWorkoutLink(date)} label="Создать разовую тренировку" variant="primary" />
          <Typography variant="caption" tone="muted">Разовая тренировка появится в календаре на выбранную дату.</Typography>
        </Card>
        <View style={workoutStyles.row}><Button href="/calendar" label="К календарю" /></View>
      </View>
    </Screen>
  );
}
