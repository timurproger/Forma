import { useCallback } from 'react';
import Svg, { Circle } from 'react-native-svg';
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
import { completionSummary, weeklyGoal as goal } from '../../src/workouts/data';
import { useResource, useWorkoutApi } from '../../src/workouts/hooks';
import { newWorkoutLink, ResourceStatus, WorkoutRow } from '../../src/workouts/ui';

const shortDate = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short' });
const percent = (weekly: number) => Math.round(weekly / goal * 100);

function weekLabel(date: Date) {
  const first = new Date(date);
  first.setDate(first.getDate() - (first.getDay() + 6) % 7);
  const last = new Date(first);
  last.setDate(last.getDate() + 6);
  return `${shortDate.format(first)} — ${shortDate.format(last)}`;
}

function WeeklyGoal({ weekly }: { weekly: number }) {
  const { colors } = useTheme();
  const width = useViewportWidth();
  const compact = width <= layout.compact;
  const narrow = width <= layout.stackedHero;
  const ringSize = compact ? 108 : 162;
  const date = useLocalDate();
  const stroke = compact ? 10 : 15;
  const r = (ringSize - stroke) / 2;
  const circumference = 2 * Math.PI * r;
  const center = ringSize / 2;

  return (
    <Card style={[styles.hero, compact && styles.compactHero, narrow && styles.narrowHero]}>
      <Glow id="weekly-goal-glow" color={colors.glow} opacity={colors.glowOpacity} />
      <View style={narrow ? styles.narrowWeekInfo : styles.weekInfo}>
        <Typography variant="eyebrow" tone="highlight">ГЛАВНАЯ ЦЕЛЬ{date ? ` · ${weekLabel(date)}` : ''}</Typography>
        <Typography variant="heading" accessibilityRole="header" style={compact ? styles.smallGoal : styles.goal}>
          План недели
        </Typography>
        <Typography variant="caption" tone="muted">{weekly >= goal ? 'Цель недели выполнена!' : `Осталось тренировок: ${goal - weekly} из ${goal}`}</Typography>
        <View style={styles.marks} accessible={false}>
          {Array.from({ length: goal }, (_, index) => (
            <View key={index} style={[
              styles.mark,
              compact && styles.smallMark,
              { borderColor: colors.line, backgroundColor: index < weekly ? colors.accent : colors.panel2 },
            ]}>
              <Icon name="dumbbell" color={index < weekly ? colors.accentText : colors.muted} size={16} />
            </View>
          ))}
        </View>
        <View style={[styles.actions, narrow && styles.narrowActions]}>
          <Button href="/calendar" icon="calendar" label="Запланировать" variant="primary" />
          <Button href={newWorkoutLink()} icon="dumbbell" label="Создать тренировку" />
        </View>
      </View>
      <View
        accessible
        accessibilityLabel={`Выполнено ${weekly} из ${goal} тренировок`}
        style={[
          styles.ring,
          {
            width: ringSize, height: ringSize, borderRadius: ringSize / 2,
            backgroundColor: colors.panel,
          },
        ]}
      >
        <Svg width={ringSize} height={ringSize} style={StyleSheet.absoluteFill} pointerEvents="none">
          <Circle cx={center} cy={center} r={r} fill="none" stroke={colors.line} strokeWidth={stroke} />
          {weekly > 0 && <Circle cx={center} cy={center} r={r} fill="none" stroke={colors.accent}
            strokeWidth={stroke} strokeDasharray={circumference}
            strokeDashoffset={circumference * (1 - Math.min(1, weekly / goal))}
            rotation={-90} originX={center} originY={center} />}
        </Svg>
        <Typography style={compact ? styles.smallRingCount : styles.ringCount}>
          {weekly}<Typography tone="muted" style={styles.ringGoal}>/{goal}</Typography>
        </Typography>
        <Typography variant="small" tone="muted">{percent(weekly)}% плана</Typography>
      </View>
    </Card>
  );
}

function DashboardStats({ weekly, total }: { weekly: number; total: number }) {
  const stats: { label: string; value: string; foot: string; icon: IconName }[] = [
    { label: 'За эту неделю', value: String(weekly), foot: 'Цель — 4 тренировки', icon: 'check' },
    { label: 'Выполнение плана', value: `${percent(weekly)}%`, foot: 'Текущая неделя', icon: 'chart' },
    { label: 'Всего выполнено', value: String(total), foot: 'За всё время', icon: 'dumbbell' },
  ];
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
  const wide = width >= layout.wide;
  const api = useWorkoutApi();
  const load = useCallback(async () => {
    const now = new Date();
    const [upcoming, completed] = await Promise.all([
      api.upcoming(now.toISOString()), api.list({ status: 'completed' }),
    ]);
    return { upcoming, ...completionSummary(completed, now) };
  }, [api]);
  const { data, error, loading, reload } = useResource(load);
  return (
    <Screen>
      <Header title="Обзор" />
      <View style={styles.stack}>
        <ResourceStatus loading={loading && !data} error={error} reload={reload} />
        {data && (
          <>
            <WeeklyGoal weekly={data.weekly} />
            <DashboardStats weekly={data.weekly} total={data.total} />
            <View style={[styles.stack, wide && styles.columns]}>
              <Card style={[styles.group, wide && styles.column]}>
                <View style={styles.cardHeader}>
                  <Typography accessibilityRole="header" variant="section" style={styles.cardTitle}>
                    Ближайшая тренировка
                  </Typography>
                  <Button href="/calendar" variant="quiet" label="Календарь" icon="arrow" />
                </View>
                {data.upcoming ? <WorkoutRow workout={data.upcoming} /> : (
                  <EmptyState title="Нет предстоящих тренировок" message="Запланируй тренировку на удобное время." />
                )}
              </Card>
              <Card style={[styles.group, wide && styles.column]}>
                <Typography accessibilityRole="header" variant="section">Последние выполненные</Typography>
                {data.recent.length === 0 && (
                  <EmptyState title="Нет выполненных занятий" message="Здесь появятся результаты тренировок." />
                )}
                {data.recent.map(workout => <WorkoutRow key={workout.id} workout={workout}
                  date={workout.completed_at ?? workout.scheduled_at} />)}
              </Card>
            </View>
          </>
        )}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  stack: { gap: spacing.section, minWidth: 0 },
  columns: { flexDirection: 'row', alignItems: 'flex-start' },
  group: { gap: 15 },
  column: { flex: 1 },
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
