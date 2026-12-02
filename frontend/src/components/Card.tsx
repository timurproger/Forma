import { useViewportWidth } from '../theme/useViewportWidth';
import { StyleSheet, View, type ViewProps } from 'react-native';
import { useTheme } from '../theme/ThemeProvider';
import { layout, radius, spacing } from '../theme/tokens';

export function Card({ style, ...props }: ViewProps) {
  const { colors } = useTheme();
  const compact = useViewportWidth() <= layout.compact;
  return <View {...props} style={[
    styles.card,
    {
      backgroundColor: colors.panel, borderColor: colors.cardBorder,
      borderRadius: compact ? radius.compactCard : radius.card,
      padding: compact ? spacing.lg : spacing.xl,
    },
    style,
  ]} />;
}

const styles = StyleSheet.create({
  card: { borderWidth: 1, minWidth: 0 },
});
