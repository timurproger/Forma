import { useLocalSearchParams, useRouter } from 'expo-router';
import { View } from 'react-native';
import { useAuth } from '../../../src/auth/AuthProvider';
import { useConnectedStudent } from '../../../src/coach/hooks';
import { profileHref } from '../../../src/coach/profileLinks';
import { Card } from '../../../src/components/Card';
import { EmptyState } from '../../../src/components/EmptyState';
import { Header } from '../../../src/components/Header';
import { Screen } from '../../../src/components/Screen';
import { Typography } from '../../../src/components/Typography';
import { WorkoutPlanner } from '../../../src/workouts/WorkoutPlanner';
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
  const router = useRouter();
  return (
    <View style={workoutStyles.stack}>
      <ResourceStatus loading={loading} error={error} reload={reload} />
      {student === null && <UnavailableStudent />}
      {student && (
        <>
          <Card style={workoutStyles.fields}>
            <Typography variant="section">{student.username}</Typography>
          </Card>
          <WorkoutPlanner studentId={student.id} blocked={loading || !!error}
            back={{ href: profileHref(student.username), label: 'К профилю ученика' }}
            onCreated={() => router.replace(profileHref(student.username))} />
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
