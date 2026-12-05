import { StyleSheet, View } from 'react-native';
import { useTheme } from '../theme/ThemeProvider';
import { radius } from '../theme/tokens';
import { Typography } from './Typography';

export function EmptyState({ title, message }: { title: string; message: string }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.empty, { backgroundColor: colors.emptyBg, borderColor: colors.emptyBorder }]}>
      <Typography style={styles.title}>{title}</Typography>
      <Typography variant="caption" tone="muted" style={styles.center}>{message}</Typography>
    </View>
  );
}

const styles = StyleSheet.create({
  empty: {
    borderStyle: 'dashed', borderWidth: 1, borderRadius: radius.empty,
    paddingVertical: 24, paddingHorizontal: 14, gap: 5,
  },
  title: { fontWeight: '700', textAlign: 'center' },
  center: { textAlign: 'center' },
});
