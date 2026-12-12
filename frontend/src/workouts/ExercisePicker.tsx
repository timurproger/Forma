import { useCallback, useState } from 'react';
import { Modal, Platform, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { EmptyState } from '../components/EmptyState';
import { FormMessage } from '../components/FormMessage';
import { Input } from '../components/Input';
import { Typography } from '../components/Typography';
import { useTheme } from '../theme/ThemeProvider';
import type { Exercise, ExerciseDraft, MeasurementType } from '../types/workout';
import { catalogEntries, filterCatalog, resolveExercise, type CatalogEntry } from './catalog';
import { measurementLabels } from './data';
import { ExerciseDiagram } from './ExerciseDiagram';
import { useMutation, useResource, useWorkoutApi } from './hooks';
import { ResourceStatus, workoutStyles } from './ui';

export function ExercisePicker({ add, selectDraft, close }: {
  close: () => void;
} & (
  | { add: (id: string, type: MeasurementType) => Promise<void>; selectDraft?: never }
  | { add?: never; selectDraft: (entry: CatalogEntry) => void }
)) {
  const { colors } = useTheme();
  const { top } = useSafeAreaInsets();
  const api = useWorkoutApi();
  const { busy, error: mutationError, run } = useMutation();
  const [search, setSearch] = useState('');
  const [group, setGroup] = useState('');
  const [draft, setDraft] = useState<ExerciseDraft>();
  const [duplicate, setDuplicate] = useState<Exercise>();
  const [validation, setValidation] = useState<string>();
  const load = useCallback(() => api.catalog({}), [api]);
  const { data, loading, error, reload } = useResource(load);
  const entries = catalogEntries(data ?? []);
  const groups = [...new Set(entries.map(entry => entry.muscle_group))];
  const matches = filterCatalog(entries, search, group);

  function changeDraft(next: ExerciseDraft | undefined) {
    setDraft(next);
    setDuplicate(undefined);
    setValidation(undefined);
  }

  async function attach(id: string, type: MeasurementType) {
    if (!add) return;
    await add(id, type);
    close();
  }

  function submit() {
    if (!draft) return;
    const payload = { ...draft, name: draft.name.trim(), muscle_group: draft.muscle_group.trim() };
    if (payload.name.length < 2 || payload.muscle_group.length < 2) {
      setValidation('Введи название и группу мышц. Минимум два символа в каждом поле.');
      return;
    }
    void run(async () => {
      const result = await resolveExercise(api, payload);
      if (result.needsConfirmation) setDuplicate(result.exercise);
      else await attach(result.exercise.id, result.exercise.measurement_type);
    });
  }

  function groupChoices(selected: string, select: (value: string) => void) {
    return groups.map(value => (
      <Button key={value} label={value} variant={value === selected ? 'primary' : 'secondary'}
        disabled={busy} onPress={() => select(value)} />
    ));
  }

  return (
    <Modal visible animationType="slide" onRequestClose={() => { if (!busy) close(); }}>
      <SafeAreaView edges={['left', 'right', 'bottom']}
        style={[styles.shell, { backgroundColor: colors.background, paddingTop: Platform.OS === 'ios' ? top : 0 }]}>
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          <Card style={workoutStyles.fields}>
            <View style={workoutStyles.row}>
              <Typography variant="heading" accessibilityRole="header" style={workoutStyles.content}>Каталог упражнений</Typography>
              <Button label="Закрыть каталог" disabled={busy} onPress={close} />
            </View>
            <Input label="Поиск по названию" value={search} maxLength={150} onChangeText={setSearch} editable={!busy} />
            <View style={workoutStyles.row}>
              <Button label="Все группы" variant={group ? 'secondary' : 'primary'} disabled={busy} onPress={() => setGroup('')} />
              {groupChoices(group, setGroup)}
            </View>
            {!selectDraft && <Button label="Создать своё упражнение" variant="primary" disabled={busy} onPress={() =>
              changeDraft({ name: search.trim(), muscle_group: group, measurement_type: 'reps' })} />}
            {draft && (
              <View style={[workoutStyles.entry, { borderColor: colors.line }]}>
                <ExerciseDiagram />
                <Input label="Название упражнения" value={draft.name} editable={!busy} maxLength={150}
                  onChangeText={name => changeDraft({ ...draft, name })} />
                <Input label="Группа мышц" value={draft.muscle_group} editable={!busy} maxLength={50}
                  onChangeText={muscle_group => changeDraft({ ...draft, muscle_group })} />
                <View style={workoutStyles.row}>
                  {groupChoices(draft.muscle_group, muscle_group => changeDraft({ ...draft, muscle_group }))}
                </View>
                <View style={workoutStyles.row}>
                  {(['reps', 'time'] as const).map(type => (
                    <Button key={type} label={measurementLabels[type]} disabled={busy}
                      variant={draft.measurement_type === type ? 'primary' : 'secondary'}
                      onPress={() => changeDraft({ ...draft, measurement_type: type })} />
                  ))}
                </View>
                <FormMessage message={validation} />
                {duplicate ? (
                  <>
                    <Typography>«{duplicate.name}» уже есть в каталоге · {duplicate.muscle_group} · {measurementLabels[duplicate.measurement_type]}</Typography>
                    <Button label="Использовать существующее" variant="primary" disabled={busy}
                      onPress={() => void run(() => attach(duplicate.id, duplicate.measurement_type))} />
                  </>
                ) : <Button label="Создать" variant="primary" disabled={busy} onPress={submit} />}
                <Button label="Закрыть форму" disabled={busy} onPress={() => changeDraft(undefined)} />
              </View>
            )}
            <ResourceStatus loading={loading || busy} error={error} reload={reload} />
            <FormMessage message={mutationError} />
            {matches.length === 0 && (
              <EmptyState title="Упражнений не найдено" message="Создай своё упражнение с этим названием или измени фильтры." />
            )}
            {matches.map(({ id, slug, name, muscle_group, measurement_type }) => (
              <View key={slug ?? id} style={[workoutStyles.entry, workoutStyles.row, { borderColor: colors.line }]}>
                <ExerciseDiagram slug={slug} />
                <View style={workoutStyles.content}>
                  <Typography>{name}</Typography>
                  <Typography variant="caption" tone="muted">{muscle_group} · {measurementLabels[measurement_type]}</Typography>
                </View>
                <Button label="Добавить" accessibilityLabel={`Добавить: ${name}`} disabled={busy}
                  onPress={() => void run(async () => {
                    if (selectDraft) {
                      selectDraft({ id, slug, name, muscle_group, measurement_type });
                      close();
                      return;
                    }
                    if (id) return attach(id, measurement_type);
                    const result = await resolveExercise(api, { name, muscle_group, measurement_type }, true);
                    await attach(result.exercise.id, result.exercise.measurement_type);
                  })} />
              </View>
            ))}
          </Card>
        </ScrollView>
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  shell: { flex: 1 },
  content: { width: '100%', maxWidth: 750, alignSelf: 'center', padding: 16 },
});
