import { useState } from 'react';
import { StyleSheet, TextInput, View, type TextInputProps } from 'react-native';
import { useTheme } from '../theme/ThemeProvider';
import { radius, systemFont } from '../theme/tokens';
import { Typography } from './Typography';

export function Input({ label, onFocus, onBlur, style, ...props }: TextInputProps & { label: string }) {
  const { colors } = useTheme();
  const [focused, setFocused] = useState(false);

  return (
    <View style={styles.field}>
      <Typography variant="caption" style={styles.label}>{label}</Typography>
      <TextInput
        {...props}
        accessibilityLabel={label}
        onFocus={(event) => { setFocused(true); onFocus?.(event); }}
        onBlur={(event) => { setFocused(false); onBlur?.(event); }}
        selectionColor={colors.highlight}
        placeholderTextColor={colors.muted}
        style={[
          styles.input,
          {
            backgroundColor: colors.input,
            color: colors.text,
            borderColor: focused ? colors.highlight : colors.line,
          },
          style,
        ]}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  field: { gap: 7 },
  label: { fontSize: 12, fontWeight: '700' },
  input: {
    minHeight: 46, borderWidth: 1, paddingHorizontal: 12, paddingVertical: 10,
    borderRadius: radius.input, fontSize: 14, fontFamily: systemFont,
  },
});
