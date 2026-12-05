import { useViewportWidth } from '../theme/useViewportWidth';
import { StyleSheet, View } from 'react-native';
import { useTheme } from '../theme/ThemeProvider';
import { layout } from '../theme/tokens';
import { Button } from './Button';
import { Icon } from './Icon';
import { useLocalDate } from './useLocalDate';
import { Typography } from './Typography';

const dateFormat = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric', month: 'long', year: 'numeric',
});

export function ThemeToggle({ compact = false }: { compact?: boolean }) {
  const { mode, toggle } = useTheme();
  return (
    <Button
      icon={mode === 'light' ? 'moon' : 'sun'}
      label={mode === 'light' ? 'Тёмная' : 'Светлая'}
      accessibilityLabel={mode === 'light' ? 'Включить тёмную тему' : 'Включить светлую тему'}
      iconOnly={compact}
      onPress={toggle}
    />
  );
}

export function Header({ title }: { title: string }) {
  const { colors } = useTheme();
  const width = useViewportWidth();
  const compact = width <= layout.compact;
  const date = useLocalDate();
  return (
    <View style={[styles.header, { marginBottom: compact ? 24 : 35 }]}>
      <View style={styles.titles}>
        <Typography variant="eyebrow" tone="highlight">FORMA / ТВОЙ ТРЕКЕР</Typography>
        <Typography variant="title" accessibilityRole="header" style={compact && styles.compactTitle}>
          {title}
        </Typography>
      </View>
      <View style={styles.tools}>
        {!compact && date && (
          <View style={styles.date}>
            <Icon name="calendar" color={colors.muted} size={16} />
            <Typography variant="caption" tone="muted">{dateFormat.format(date)}</Typography>
          </View>
        )}
        <ThemeToggle compact={width < layout.desktop} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
  titles: { gap: 7, flexShrink: 1 },
  tools: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  date: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  compactTitle: { fontSize: 27, lineHeight: 33 },
});
