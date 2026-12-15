import { useViewportWidth } from '../../src/theme/useViewportWidth';
import { useLocalSearchParams } from 'expo-router';
import { useCallback, useMemo, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Button } from '../../src/components/Button';
import { Card } from '../../src/components/Card';
import { EmptyState } from '../../src/components/EmptyState';
import { Header } from '../../src/components/Header';
import { Screen } from '../../src/components/Screen';
import { Typography } from '../../src/components/Typography';
import { useLocalDate } from '../../src/components/useLocalDate';
import { useTheme } from '../../src/theme/ThemeProvider';
import { layout, radius, spacing } from '../../src/theme/tokens';
import { localDay, monthFilters, workoutsByDay } from '../../src/workouts/data';
import { useResource, useWorkoutApi } from '../../src/workouts/hooks';
import { planWorkoutLink, ResourceStatus, WorkoutRow } from '../../src/workouts/ui';

const weekdays = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
const monthFormat = new Intl.DateTimeFormat('ru-RU', { month: 'long', year: 'numeric' });
const dayFormat = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'long' });
const sameDay = (a: Date, b: Date) => a.toDateString() === b.toDateString();

export default function CalendarScreen() {
  const today = useLocalDate();
  const { date } = useLocalSearchParams<{ date?: string }>();
  const requested = typeof date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(date)
    ? new Date(`${date}T12:00:00`) : undefined;
  const selected = requested && localDay(requested) === date ? requested : today;
  return (
    <Screen>
      <Header title="Календарь" />
      {today && selected && <CalendarContent key={date ?? 'calendar'} today={today} initialDay={selected} />}
    </Screen>
  );
}

function CalendarContent({ today, initialDay }: { today: Date; initialDay: Date }) {
  const { colors } = useTheme();
  const width = useViewportWidth();
  const [month, setMonth] = useState(() => new Date(initialDay.getFullYear(), initialDay.getMonth(), 1));
  const [selected, setSelected] = useState(initialDay);
  const api = useWorkoutApi();
  const load = useCallback(() => api.list(monthFilters(month)), [api, month]);
  const { data, error, loading, reload } = useResource(load);
  const days = useMemo(() => workoutsByDay(data ?? []), [data]);
  const selectedWorkouts = days.get(localDay(selected)) ?? [];
  const compact = width <= layout.compact;
  const wide = width >= layout.wide;
  const leadingDays = (month.getDay() + 6) % 7;
  const daysInMonth = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const rows = Math.ceil((leadingDays + daysInMonth) / 7);

  function changeMonth(direction: number) {
    const next = new Date(month.getFullYear(), month.getMonth() + direction, 1);
    setMonth(next);
    setSelected(next);
  }

  return (
    <View style={[styles.layout, wide && styles.wide]}>
      <Card style={[wide && styles.wideCalendar, compact && styles.compactCalendar]}>
        <View style={styles.toolbar}>
          <Button icon="left" iconOnly label="Предыдущий месяц" onPress={() => changeMonth(-1)} />
          <Typography variant={compact ? 'section' : 'heading'} accessibilityRole="header" style={styles.month}>
            {monthFormat.format(month)}
          </Typography>
          <Button icon="arrow" iconOnly label="Следующий месяц" onPress={() => changeMonth(1)} />
        </View>
        <View style={styles.row}>
          {weekdays.map((day) => (
            <Typography key={day} variant="small" tone="muted" style={styles.weekday}>{day}</Typography>
          ))}
        </View>
        <View style={[styles.grid, { borderColor: colors.line }]}>
          {Array.from({ length: rows }, (_, row) => (
            <View key={row} style={styles.row}>
              {Array.from({ length: 7 }, (_, column) => {
                const date = new Date(month.getFullYear(), month.getMonth(), row * 7 + column - leadingDays + 1);
                const outside = date.getMonth() !== month.getMonth();
                const entries = days.get(localDay(date)) ?? [];
                const planned = entries.some(workout => workout.status === 'planned');
                const completed = entries.some(workout => workout.status === 'completed');
                const isToday = sameDay(date, today);
                const isSelected = sameDay(date, selected);
                return (
                  <Pressable
                    key={column}
                    accessibilityRole="button"
                    accessibilityLabel={`${dayFormat.format(date)}${planned ? ', есть запланированные' : ''}${completed ? ', есть завершённые' : ''}`}
                    accessibilityState={{ selected: isSelected }}
                    onPress={() => {
                      setSelected(date);
                      if (outside) setMonth(new Date(date.getFullYear(), date.getMonth(), 1));
                    }}
                    style={({ pressed }) => [
                      styles.day, compact && styles.compactDay,
                      {
                        borderColor: colors.line,
                        backgroundColor: isSelected || pressed ? colors.activeBg
                          : outside ? colors.dayOutside : colors.panel,
                      },
                    ]}
                  >
                    <View style={[styles.dayNumber, isToday && { backgroundColor: colors.accent }]}>
                      <Typography variant="small" style={{
                        color: isToday ? colors.accentText : outside ? colors.muted : colors.dayText,
                        fontWeight: '700',
                      }}>{date.getDate()}</Typography>
                    </View>
                    <View style={styles.dots}>
                      {planned && <View style={[styles.dot, { backgroundColor: colors.muted }]} />}
                      {completed && <View style={[styles.dot, { backgroundColor: colors.accent }]} />}
                    </View>
                  </Pressable>
                );
              })}
            </View>
          ))}
        </View>
        <View style={styles.legend}>
          <View style={[styles.dot, { backgroundColor: colors.muted }]} />
          <Typography variant="small" tone="muted">Запланированы</Typography>
          <View style={[styles.dot, { backgroundColor: colors.accent }]} />
          <Typography variant="small" tone="muted">Завершены</Typography>
        </View>
      </Card>
      <Card style={[styles.aside, wide && { width: 295 }]}>
        <Typography variant="section" accessibilityRole="header">{dayFormat.format(selected)}</Typography>
        <Button href={planWorkoutLink(localDay(selected))} label="Добавить тренировку" variant="primary" />
        <ResourceStatus loading={loading} error={error} reload={reload} />
        {data && selectedWorkouts.length === 0 && !error && (
          <EmptyState title="Нет тренировок на этот день" message="Выбери другую дату или запланируй тренировку." />
        )}
        {selectedWorkouts.map(workout => <WorkoutRow key={workout.id} workout={workout} />)}
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  layout: { gap: spacing.section },
  wide: { flexDirection: 'row', alignItems: 'flex-start' },
  wideCalendar: { flex: 1 },
  compactCalendar: { padding: 10 },
  toolbar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8, marginBottom: 10 },
  month: { textTransform: 'capitalize', textAlign: 'center', flexShrink: 1 },
  row: { flexDirection: 'row' },
  weekday: { flex: 1, textAlign: 'center', textTransform: 'uppercase', fontWeight: '700', paddingVertical: 8 },
  grid: { borderLeftWidth: 1, borderTopWidth: 1, borderRadius: radius.nav, overflow: 'hidden' },
  day: { flex: 1, minWidth: 0, minHeight: 108, borderRightWidth: 1, borderBottomWidth: 1, padding: 6 },
  compactDay: { minHeight: 66, padding: 3 },
  dayNumber: { width: 25, height: 25, borderRadius: 8, alignItems: 'center', justifyContent: 'center' },
  legend: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 6, marginTop: 10 },
  dots: { flexDirection: 'row', gap: 4, paddingHorizontal: 3, marginTop: 4 },
  dot: { width: 7, height: 7, borderRadius: 4 },
  aside: { gap: 13 },
});
