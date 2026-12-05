import { StyleSheet, View } from 'react-native';
import { useTheme } from '../theme/ThemeProvider';
import { Typography } from './Typography';

export function Brand() {
  const { colors } = useTheme();
  return (
    <View style={styles.container} accessible accessibilityLabel="Forma Training Studio">
      <View style={[styles.mark, { backgroundColor: colors.accent }]}>
        <Typography style={[styles.letter, { color: colors.accentText }]}>F</Typography>
      </View>
      <View>
        <Typography style={styles.word}>FORMA</Typography>
        <Typography variant="small" tone="muted" style={styles.sub}>TRAINING STUDIO</Typography>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  mark: { width: 43, height: 43, borderRadius: 14, alignItems: 'center', justifyContent: 'center' },
  letter: { fontSize: 26, lineHeight: 31, fontWeight: '900' },
  word: { fontSize: 23, lineHeight: 25, letterSpacing: 1.8, fontWeight: '900' },
  sub: { marginTop: 3, letterSpacing: 0.3 },
});
