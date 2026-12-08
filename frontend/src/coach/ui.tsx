import type { PropsWithChildren } from 'react';
import { StyleSheet, View } from 'react-native';
import type { IncomingInvitation, InvitationAction, TrainerConnection } from '../api/coach';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { FormMessage } from '../components/FormMessage';
import { Typography } from '../components/Typography';
import { useTheme } from '../theme/ThemeProvider';
import { spacing } from '../theme/tokens';

export function CoachSection({ title, count, children }: PropsWithChildren<{ title: string; count?: number }>) {
  const { colors } = useTheme();
  return (
    <Card style={styles.section}>
      <View style={styles.heading}>
        <Typography variant="heading" accessibilityRole="header">{title}</Typography>
        {count !== undefined && (
          <View style={[styles.count, { backgroundColor: colors.activeBg }]}>
            <Typography variant="caption" style={{ color: colors.activeText }}
              accessibilityLabel={`Ожидающих приглашений: ${count}`}>{count}</Typography>
          </View>
        )}
      </View>
      {children}
    </Card>
  );
}

function Person({ name, caption }: { name: string; caption: string }) {
  const { colors } = useTheme();
  const initial = Array.from(name.trim())[0]?.toLocaleUpperCase() ?? '?';
  return (
    <View style={styles.person}>
      <View accessible={false} aria-hidden style={[styles.avatar, { backgroundColor: colors.activeBg }]}>
        <Typography variant="section" style={{ color: colors.activeText }}>{initial}</Typography>
      </View>
      <View style={styles.personText}>
        <Typography variant="section">{name}</Typography>
        <Typography variant="caption" tone="muted">{caption}</Typography>
      </View>
    </View>
  );
}

export function TrainerRow({ connection }: { connection: TrainerConnection }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.row, { borderTopColor: colors.line }]}>
      <Person name={connection.user.username} caption={connection.user.role === 'trainer' ? 'Тренер' : 'Ученик'} />
    </View>
  );
}

export function InvitationRow({ invitation, busy, error, respond, reload }: {
  invitation: IncomingInvitation; busy?: boolean; error?: string;
  respond: (id: string, action: InvitationAction) => void; reload: () => void;
}) {
  const { colors } = useTheme();
  const name = invitation.trainer?.username ?? 'Тренер недоступен';
  return (
    <View style={[styles.row, { borderTopColor: colors.line }]} accessibilityState={{ busy }}>
      <Person name={name} caption={busy ? 'Отправляем ответ…' : 'Приглашение от тренера'} />
      <View style={styles.actions}>
        <Button label="Принять" accessibilityLabel={`Принять приглашение: ${name}`}
          variant="primary" disabled={busy} onPress={() => respond(invitation.id, 'accept')} />
        <Button label="Отклонить" accessibilityLabel={`Отклонить приглашение: ${name}`}
          disabled={busy} onPress={() => respond(invitation.id, 'decline')} />
      </View>
      <FormMessage message={error} />
      {error && <View style={styles.actions}><Button label="Обновить список" variant="quiet" onPress={reload} /></View>}
    </View>
  );
}

const styles = StyleSheet.create({
  section: { flex: 1, gap: spacing.md },
  heading: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: spacing.sm },
  count: { minWidth: 28, paddingHorizontal: spacing.sm, paddingVertical: 3, borderRadius: 16, alignItems: 'center' },
  row: { borderTopWidth: 1, paddingTop: spacing.md, gap: spacing.sm },
  person: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  avatar: { width: 42, height: 42, borderRadius: 21, alignItems: 'center', justifyContent: 'center' },
  personText: { flex: 1, minWidth: 0 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
});
