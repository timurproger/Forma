import { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useAuth } from '../../src/auth/AuthProvider';
import { useStudentCoach } from '../../src/coach/hooks';
import { CoachSection, InvitationRow, TrainerRow } from '../../src/coach/ui';
import { Button } from '../../src/components/Button';
import { Card } from '../../src/components/Card';
import { EmptyState } from '../../src/components/EmptyState';
import { FormMessage } from '../../src/components/FormMessage';
import { Header } from '../../src/components/Header';
import { Screen } from '../../src/components/Screen';
import { layout, spacing } from '../../src/theme/tokens';
import { useViewportWidth } from '../../src/theme/useViewportWidth';
import { ResourceStatus, workoutStyles } from '../../src/workouts/ui';

export default function CoachScreen() {
  const auth = useAuth();
  if (auth.status !== 'authenticated') return null;
  return auth.user.role === 'student' ? <StudentCoach key={auth.user.id} /> : <TrainerPlaceholder />;
}

function StudentCoach() {
  const { trainers, invitations, status, notice, respond } = useStudentCoach();
  const wide = useViewportWidth() >= layout.wide;
  return (
    <Screen>
      <Header title="Тренер" />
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

const trainerTabs = ['Все', 'Приглашения'];

function TrainerPlaceholder() {
  const [selected, setSelected] = useState(0);
  return (
    <Screen>
      <Header title="Мои ученики" />
      <Card style={workoutStyles.fields}>
        <View style={workoutStyles.row}>
          {trainerTabs.map((label, index) => (
            <Button key={label} label={label} variant={index === selected ? 'primary' : 'secondary'}
              onPress={() => setSelected(index)} />
          ))}
        </View>
        <EmptyState title={trainerTabs[selected]} message="Связь тренеров с учениками появится в следующей версии." />
      </Card>
    </Screen>
  );
}

const styles = StyleSheet.create({
  sections: { gap: spacing.section },
  columns: { flexDirection: 'row', alignItems: 'flex-start' },
  notice: { marginBottom: spacing.md },
});
