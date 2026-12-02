import { useViewportWidth } from '../../src/theme/useViewportWidth';
import { StyleSheet, View } from 'react-native';
import { Button } from '../../src/components/Button';
import { Card } from '../../src/components/Card';
import { EmptyState } from '../../src/components/EmptyState';
import { Glow } from '../../src/components/Glow';
import { Header } from '../../src/components/Header';
import { Icon, type IconName } from '../../src/components/Icon';
import { Screen } from '../../src/components/Screen';
import { Typography } from '../../src/components/Typography';
import { useLocalDate } from '../../src/components/useLocalDate';
import { useTheme } from '../../src/theme/ThemeProvider';
import { layout, spacing } from '../../src/theme/tokens';

const goal = 4;
const shortDate = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short' });
const stats: { label: string; value: string; foot: string; icon: IconName }[] = [
  { label: 'За эту неделю', value: '0', foot: 'Цель — 4 тренировки', icon: 'check' },
  { label: 'Выполнение плана', value: '0%', foot: 'Текущая неделя', icon: 'chart' },
  { label: 'Всего выполнено', value: '0', foot: 'За всё время', icon: 'dumbbell' },
];

function weekLabel(date: Date) {
  const first = new Date(date);
  first.setDate(first.getDate() - (first.getDay() + 6) % 7);
  const last = new Date(first);
  last.setDate(last.getDate() + 6);
  return `${shortDate.format(first)} — ${shortDate.format(last)}`;
}

function WeeklyGoal() {
  const { colors } = useTheme();
  const width = useViewportWidth();
  const compact = width <= layout.compact;
  const narrow = width <= layout.stackedHero;
  const ringSize = compact ? 108 : 162;
  const date = useLocalDate();

  return (
    <Card style={[styles.hero, compact && styles.compactHero, narrow && styles.narrowHero]}>
      <Glow id="weekly-goal-glow" color={colors.glow} opacity={colors.glowOpacity} />
      <View style={narrow ? styles.narrowWeekInfo : styles.weekInfo}>
        <Typography variant="eyebrow" tone="highlight">ГЛАВНАЯ ЦЕЛЬ{date ? ` · ${weekLabel(date)}` : ''}</Typography>
        <Typography variant="heading" accessibilityRole="header" style={compact ? styles.smallGoal : styles.goal}>
          План недели
        </Typography>
        <Typography variant="caption" tone="muted">Осталось {goal} из {goal} тренировок. Продолжай!</Typography>
        <View style={styles.marks} accessible={false}>
          {Array.from({ length: goal }, (_, index) => (
            <View key={index} style={[
              styles.mark,
              compact && styles.smallMark,
              { borderColor: colors.line, backgroundColor: colors.panel2 },
            ]}>
              <Icon name="dumbbell" color={colors.muted} size={16} />
            </View>
          ))}
        </View>
        <View style={[styles.actions, narrow && styles.narrowActions]}>
          <Button href="/calendar" icon="calendar" label="Запланировать" variant="primary" />
          <Button href="/workouts" icon="check" label="Добавить выполненную" />
        </View>
      </View>
      <View
        accessible
        accessibilityLabel={`Выполнено 0 из ${goal} тренировок`}
        style={[
          styles.ring,
          {
            width: ringSize, height: ringSize, borderRadius: ringSize / 2,
            borderWidth: compact ? 10 : 15, borderColor: colors.line,
            backgroundColor: colors.panel,
          },
        ]}
      >
        <Typography style={compact ? styles.smallRingCount : styles.ringCount}>
          0<Typography tone="muted" style={styles.ringGoal}>/{goal}</Typography>
        </Typography>
        <Typography variant="small" tone="muted">0% плана</Typography>
      </View>
    </Card>
  );
}

function DashboardStats() {
  const { colors } = useTheme();
  const width = useViewportWidth();
  const compact = width <= layout.compact;
  return (
    <View style={[styles.stats, compact && { gap: width <= layout.stackedHero ? 6 : 9 }]}>
      {stats.map((stat) => (
        <Card key={stat.label} style={[styles.stat, compact && styles.smallStat]}>
          <View style={styles.statTop}>
            <Typography variant="small" tone="muted" style={styles.statLabel}>{stat.label}</Typography>
            {!compact && <Icon name={stat.icon} color={colors.highlight} size={17} />}
          </View>
          <Typography style={compact ? styles.smallStatNumber : styles.statNumber}>{stat.value}</Typography>
          <Typography variant="small" tone="muted">{stat.foot}</Typography>
        </Card>
      ))}
    </View>
  );
}

export default function HomeScreen() {
  const width = useViewportWidth();
  const wide = width > layout.compact;
  return (
    <Screen>
      <Header title="Обзор" />
      <View style={styles.stack}>
        <WeeklyGoal />
        <DashboardStats />
        <View style={[styles.stack, wide && styles.columns]}>
          <View style={[styles.stack, wide && { flex: 1.65 }]}>
            <Card style={styles.group}>
              <View style={styles.cardHeader}>
                <Typography accessibilityRole="header" variant="section" style={styles.cardTitle}>Ближайшие тренировки</Typography>
                <Button href="/calendar" variant="quiet" label="Календарь" icon="arrow" />
              </View>
              <EmptyState title="Тренировок пока нет" message="Здесь появятся запланированные занятия." />
            </Card>
            <Card style={styles.group}>
              <Typography accessibilityRole="header" variant="section">Последние выполненные</Typography>
              <EmptyState title="Нет выполненных занятий" message="Здесь появятся результаты тренировок." />
            </Card>
          </View>
          <View style={[styles.stack, wide && { flex: 1 }]}>
            <Card style={styles.group}>
              <Typography accessibilityRole="header" variant="section">Мои программы</Typography>
              <EmptyState title="Программ ещё нет" message="Здесь появятся твои программы тренировок." />
              <Button href="/workouts" label="Тренировки" icon="dumbbell" />
            </Card>
            <Card style={styles.group}>
              <Typography accessibilityRole="header" variant="section">Последние 8 недель</Typography>
              <EmptyState title="Пока нет данных" message="Здесь будет виден прогресс по недельной цели." />
            </Card>
          </View>
        </View>
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  stack: { gap: spacing.section, minWidth: 0 },
  columns: { flexDirection: 'row', alignItems: 'flex-start' },
  group: { gap: 15 },
  hero: { flexDirection: 'row', paddingVertical: 30, paddingHorizontal: 34, gap: 22, alignItems: 'center', overflow: 'hidden' },
  compactHero: { padding: 19, paddingHorizontal: 19, paddingVertical: 19, alignItems: 'flex-start', gap: 11 },
  narrowHero: { flexDirection: 'column-reverse' },
  weekInfo: { flex: 1, minWidth: 0 },
  narrowWeekInfo: { width: '100%', minWidth: 0 },
  goal: { fontSize: 27, lineHeight: 33, marginVertical: 7 },
  smallGoal: { fontSize: 23, lineHeight: 29, marginVertical: 6 },
  marks: { flexDirection: 'row', gap: 8, marginVertical: 15 },
  mark: { width: 36, height: 36, borderWidth: 1, borderRadius: 11, alignItems: 'center', justifyContent: 'center' },
  smallMark: { width: 29, height: 29 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: 9 },
  narrowActions: { flexDirection: 'column', flexWrap: 'nowrap' },
  ring: { justifyContent: 'center', alignItems: 'center', gap: 4 },
  ringCount: { fontSize: 44, lineHeight: 48, letterSpacing: -2, fontWeight: '800' },
  smallRingCount: { fontSize: 29, lineHeight: 34, fontWeight: '800' },
  ringGoal: { fontSize: 18, letterSpacing: 0 },
  stats: { flexDirection: 'row', gap: 14 },
  stat: { flex: 1, padding: 20, borderRadius: 17, gap: 8 },
  smallStat: { padding: 10, gap: 5 },
  statTop: { flexDirection: 'row', justifyContent: 'space-between', gap: 3, minHeight: 21 },
  statLabel: { flex: 1 },
  statNumber: { fontSize: 32, lineHeight: 38, letterSpacing: -1.5, fontWeight: '800' },
  smallStatNumber: { fontSize: 24, lineHeight: 29, letterSpacing: -0.5, fontWeight: '800' },
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 4 },
  cardTitle: { flexShrink: 1 },
});
