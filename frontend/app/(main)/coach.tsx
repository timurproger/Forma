import { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useAuth } from '../../src/auth/AuthProvider';
import { usePublicProfile, useStudentCoach, useTrainerCoach } from '../../src/coach/hooks';
import { validateUsername } from '../../src/auth/validation';
import { isProfileUsername } from '../../src/coach/profileLinks';
import { StudentProfileCard } from '../../src/coach/StudentProfileCard';
import { CoachSection, InvitationRow, OutgoingRow, ProfileLink, ProfilePerson, StudentRow, TrainerRow } from '../../src/coach/ui';
import { Button } from '../../src/components/Button';
import { EmptyState } from '../../src/components/EmptyState';
import { FormMessage } from '../../src/components/FormMessage';
import { Input } from '../../src/components/Input';
import { Header } from '../../src/components/Header';
import { Screen } from '../../src/components/Screen';
import { layout, spacing } from '../../src/theme/tokens';
import { useViewportWidth } from '../../src/theme/useViewportWidth';
import { ResourceStatus } from '../../src/workouts/ui';

export default function CoachScreen() {
  const auth = useAuth();
  if (auth.status !== 'authenticated') return null;
  return auth.user.role === 'student' ? <StudentCoach key={auth.user.id} username={auth.user.username} /> : <TrainerCoach key={auth.user.id} />;
}

function StudentCoach({ username }: { username: string }) {
  const { trainers, invitations, status, notice, respond } = useStudentCoach();
  const wide = useViewportWidth() >= layout.wide;
  return (
    <Screen>
      <Header title="Тренер" />
      <View style={styles.profile}><StudentProfileCard username={username} /></View>
      {notice && <View style={styles.notice}><FormMessage message={notice} error={false} /></View>}
      <View style={[styles.sections, wide && styles.columns]}>
        <CoachSection title="Мои тренеры">
          <ResourceStatus loading={trainers.loading} error={trainers.error} reload={trainers.reload} />
          {trainers.data?.length === 0 && (
            <EmptyState title="Тренеров пока нет" message="Подключённые тренеры появятся здесь после принятия приглашения." />
          )}
          {trainers.data?.map(connection => <TrainerRow key={connection.id} connection={connection} />)}
        </CoachSection>
        <CoachSection title="Приглашения" count={invitations.data?.length}>
          <ResourceStatus loading={invitations.loading} error={invitations.error} reload={invitations.reload} />
          {invitations.data?.length === 0 && (
            <EmptyState title="Новых приглашений нет" message="Здесь появятся приглашения от тренеров." />
          )}
          {invitations.data?.map(invitation => (
            <InvitationRow key={invitation.id} invitation={invitation}
              {...status[invitation.id]} respond={respond} reload={invitations.reload} />
          ))}
        </CoachSection>
      </View>
    </Screen>
  );
}

function TrainerCoach() {
  const { students, invitations } = useTrainerCoach();
  const wide = useViewportWidth() >= layout.wide;
  return (
    <Screen>
      <Header title="Мои ученики" />
      <View style={styles.sections}>
        <UserSearch />
        <View style={[styles.sections, wide && styles.columns]}>
          <CoachSection title="Подключённые ученики">
            <ResourceStatus loading={students.loading} error={students.error} reload={students.reload} />
            {students.data?.length === 0 && (
              <EmptyState title="Учеников пока нет" message="После принятия приглашения ученик появится здесь." />
            )}
            {students.data?.map(connection => <StudentRow key={connection.id} connection={connection} />)}
          </CoachSection>
          <CoachSection title="Исходящие приглашения">
            <ResourceStatus loading={invitations.loading} error={invitations.error} reload={invitations.reload} />
            {invitations.data?.length === 0 && (
              <EmptyState title="Приглашений пока нет" message="Найди ученика по имени пользователя и открой его профиль." />
            )}
            {invitations.data?.map(invitation =>
              <OutgoingRow key={invitation.id} invitation={invitation} reload={invitations.reload} />)}
          </CoachSection>
        </View>
      </View>
    </Screen>
  );
}

function UserSearch() {
  const [query, setQuery] = useState('');
  const [username, setUsername] = useState<string>();
  const [validation, setValidation] = useState<string>();
  const result = usePublicProfile(username);

  function search() {
    const name = query.trim();
    const error = validateUsername(name) ?? (isProfileUsername(name) ? undefined : 'Проверь имя пользователя.');
    setValidation(error);
    if (error) setUsername(undefined);
    else if (name === username) void result.reload();
    else setUsername(name);
  }

  return (
    <CoachSection title="Поиск пользователя">
      <Input label="Имя пользователя" value={query} onChangeText={value => {
        setQuery(value);
        setUsername(undefined);
        setValidation(undefined);
      }} onSubmitEditing={search} autoCapitalize="none" autoCorrect={false} returnKeyType="search" maxLength={100} />
      <View style={styles.actions}><Button label="Найти" variant="primary" onPress={search} /></View>
      <FormMessage message={validation} />
      {username && (
        <>
          <ResourceStatus loading={result.loading} error={result.error} reload={result.reload} />
          {result.data === null && <EmptyState title="Пользователь не найден" message="Проверь написание имени." />}
          {result.data && (
            <>
              <ProfilePerson user={result.data} />
              <View style={styles.actions}><ProfileLink user={result.data} /></View>
            </>
          )}
        </>
      )}
    </CoachSection>
  );
}

const styles = StyleSheet.create({
  sections: { gap: spacing.section },
  columns: { flexDirection: 'row', alignItems: 'flex-start' },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  profile: { marginBottom: spacing.section },
  notice: { marginBottom: spacing.md },
});
