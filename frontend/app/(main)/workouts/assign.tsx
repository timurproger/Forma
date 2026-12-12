import { useLocalSearchParams } from 'expo-router';
import { View } from 'react-native';
import { studentAssignments, workoutLibrary } from '../../../src/api/workoutPlanning';
import { useAuth } from '../../../src/auth/AuthProvider';
import { useConnectedStudent } from '../../../src/coach/hooks';
import { profileHref } from '../../../src/coach/profileLinks';
import { Button } from '../../../src/components/Button';
import { Card } from '../../../src/components/Card';
import { EmptyState } from '../../../src/components/EmptyState';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import { Typography } from '../../../src/components/Typography';
import { TemplateDraft } from '../../../src/workouts/TemplateDraft';
import { ResourceStatus, workoutStyles } from '../../../src/workouts/ui';

export default function AssignWorkoutScreen() {
  const { studentId } = useLocalSearchParams<{ studentId?: string }>();
  const auth = useAuth();
  const allowed = auth.status === 'authenticated' && auth.user.role === 'trainer' && typeof studentId === 'string';
  return (
    <Screen>
      <Header title="Назначить тренировку" />
      {allowed ? <Assignment key={studentId} studentId={studentId} /> : <UnavailableStudent />}
    </Screen>
  );
}

function Assignment({ studentId }: { studentId: string }) {
  const { data: student, error, loading, reload } = useConnectedStudent(studentId);
  return (
    <View style={workoutStyles.stack}>
      <ResourceStatus loading={loading} error={error} reload={reload} />
      {student === null && <UnavailableStudent />}
      {student && !error && (
        <>
          <Card style={workoutStyles.fields}>
            <Typography variant="section">{student.username}</Typography>
            <View style={workoutStyles.row}>
              <Button label="Выбрать готовую тренировку" disabled />
              <Button href={profileHref(student.username)} label="К профилю ученика" />
            </View>
            <Typography variant="caption" tone="muted">{workoutLibrary.reason}</Typography>
          </Card>
          <TemplateDraft feature={studentAssignments} scheduling assignment />
        </>
      )}
    </View>
  );
}

function UnavailableStudent() {
  return (
    <EmptyState title="Назначение недоступно" message="Назначать тренировки можно только подключённым ученикам." />
  );
}
