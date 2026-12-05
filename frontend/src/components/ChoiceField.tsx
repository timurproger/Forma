import { Pressable, StyleSheet, View } from 'react-native';
import { useTheme } from '../theme/ThemeProvider';
import { radius } from '../theme/tokens';
import { Typography } from './Typography';

export function ChoiceField<T extends string>({ label, options, value, onChange, disabled }: {
  label: string;
  options: readonly { value: T; label: string }[];
  value: T;
  onChange(value: T): void;
  disabled?: boolean;
}) {
  const { colors } = useTheme();
  return (
    <View style={styles.field}>
      <Typography variant="caption" style={styles.label}>{label}</Typography>
      <View style={styles.options}>
        {options.map((option) => (
          <Pressable
            key={option.value}
            accessibilityRole="radio"
            accessibilityState={{ checked: option.value === value, disabled }}
            disabled={disabled}
            onPress={() => onChange(option.value)}
            style={[
              styles.option,
              {
                backgroundColor: option.value === value ? colors.activeBg : colors.button,
                borderColor: option.value === value ? colors.accentBorder : colors.line,
              },
            ]}
          >
            <Typography variant="caption" style={option.value === value && { color: colors.activeText }}>
              {option.label}
            </Typography>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  field: { gap: 7 },
  label: { fontSize: 12, fontWeight: '700' },
  options: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  option: {
    minHeight: 44, paddingHorizontal: 10, paddingVertical: 6, borderWidth: 1,
    borderRadius: radius.input, alignItems: 'center', justifyContent: 'center',
  },
});
