import { Redirect, useLocalSearchParams } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '../../src/auth/AuthProvider';
import { studentAssignments } from '../../src/api/workoutPlanning';
import { usePublicProfile, useTrainerInvitation } from '../../src/coach/hooks';
import { ShareProfile } from '../../src/coach/ProfileShare';
import { isProfileUsername } from '../../src/coach/profileLinks';
import { ProfilePerson } from '../../src/coach/ui';
import { Button } from '../../src/components/Button';
import { Card } from '../../src/components/Card';
import { EmptyState } from '../../src/components/EmptyState';
import { FormMessage } from '../../src/components/FormMessage';
import { Header } from '../../src/components/Header';
import { Screen } from '../../src/components/Screen';
import { SessionLoading } from '../../src/components/SessionLoading';
import { Typography } from '../../src/components/Typography';
import { spacing } from '../../src/theme/tokens';
import type { UserRole } from '../../src/types/auth';
import { ResourceStatus } from '../../src/workouts/ui';

export default function PublicProfileScreen() {
  const { username } = useLocalSearchParams<{ username?: string }>();
  const auth = useAuth();
  const valid = isProfileUsername(username);
  if (auth.status === 'loading') return <SessionLoading />;
  if (auth.status === 'unauthenticated') {
    return <Redirect href={valid ? { pathname: '/login', params: { profile: username } } : '/login'} />;
  }

  return (
    <SafeAreaView style={styles.shell}>
      <Screen>
        <Header title="Профиль пользователя" />
        <View style={styles.content}>
          <View style={styles.actions}>
            <Button href="/coach" label={auth.user.role === 'trainer' ? 'К моим ученикам' : 'К тренерам'} />
          </View>
          {valid ? <PublicProfile key={username} username={username} viewerRole={auth.user.role} />
            : <EmptyState title="Профиль не найден" message="Проверь имя пользователя в ссылке." />}
        </View>
      </Screen>
    </SafeAreaView>
  );
}

function PublicProfile({ username, viewerRole }: { username: string; viewerRole: UserRole }) {
  const { data: user, loading, error, reload } = usePublicProfile(username);
  return (
    <Card style={styles.content}>
      <ResourceStatus loading={loading} error={error} reload={reload} />
      {user === null && <EmptyState title="Профиль не найден" message="Проверь имя пользователя в ссылке." />}
      {user && (
        <>
          <ProfilePerson user={user} />
          <ShareProfile username={user.username} />
          {viewerRole === 'trainer' && user.role === 'student' && <SendInvitation key={user.id} studentId={user.id} />}
        </>
      )}
    </Card>
  );
}

function SendInvitation({ studentId }: { studentId: string }) {
  const { availability, busy, error, sent, send } = useTrainerInvitation(studentId);
  const state = availability.data;
  const message = state?.connected ? 'Ученик уже подключён.'
    : sent ? 'Приглашение отправлено.' : state?.pending ? 'Приглашение уже отправлено и ожидает ответа.' : undefined;
  return (
    <View style={styles.content}>
      <ResourceStatus loading={availability.loading && !busy} error={availability.error} reload={availability.reload} />
      <FormMessage message={message} error={false} />
      {!message && <FormMessage message={error} />}
      {!message && state && !availability.error && (
        <View style={styles.actions}>
          <Button label={busy ? 'Отправляем…' : 'Пригласить в ученики'} variant="primary"
            disabled={busy || availability.loading} onPress={send} />
        </View>
      )}
      {state?.connected && !availability.loading && !availability.error && (
        <View style={styles.content}>
          <Typography variant="section" accessibilityRole="header">Назначенные тренировки</Typography>
          <Typography variant="caption" tone="muted">{studentAssignments.reason}</Typography>
          <View style={styles.actions}>
            <Button href={{ pathname: '/workouts/assign', params: { studentId } }} label="Назначить тренировку" />
          </View>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  shell: { flex: 1 },
  content: { gap: spacing.md },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
});
