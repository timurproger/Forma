import type { Href } from 'expo-router';
import { StyleSheet, type StyleProp, type ViewStyle } from 'react-native';
import { useTheme } from '../theme/ThemeProvider';
import { radius } from '../theme/tokens';
import { Icon, type IconName } from './Icon';
import { RoutedPressable } from './RoutedPressable';
import { Typography } from './Typography';

type Props = {
  label: string;
  accessibilityLabel?: string;
  variant?: 'primary' | 'secondary' | 'quiet';
  icon?: IconName;
  iconOnly?: boolean;
  onPress?: () => void;
  href?: Href;
  disabled?: boolean;
  style?: StyleProp<ViewStyle>;
};

export function Button({
  label, accessibilityLabel = label, variant = 'secondary',
  icon, iconOnly, onPress, href, disabled, style,
}: Props) {
  const { colors } = useTheme();
  const color = variant === 'primary' ? colors.accentText
    : variant === 'quiet' ? colors.link : colors.text;
  const borderColor = variant === 'primary' ? colors.accentBorder
    : variant === 'quiet' ? 'transparent' : colors.buttonBorder;
  const backgroundColor = variant === 'primary' ? colors.accent
    : variant === 'quiet' ? 'transparent' : colors.button;
  return (
    <RoutedPressable
      href={disabled ? undefined : href}
      accessibilityLabel={accessibilityLabel}
      accessibilityRole={href ? 'link' : 'button'}
      accessibilityState={{ disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button, iconOnly && styles.iconOnly,
        { borderColor, backgroundColor },
        (disabled || pressed) && { opacity: disabled ? 0.48 : 0.72 },
        style,
      ]}
    >
      {icon && <Icon name={icon} color={color} size={16} />}
      {!iconOnly && (
        <Typography variant="caption" style={[styles.label, { color }]}>{label}</Typography>
      )}
    </RoutedPressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: 44, paddingHorizontal: 15, paddingVertical: 8, borderWidth: 1,
    borderRadius: radius.button, flexDirection: 'row', alignItems: 'center',
    justifyContent: 'center', gap: 8,
  },
  iconOnly: { width: 44, paddingHorizontal: 0 },
  label: { fontWeight: '700', textAlign: 'center', flexShrink: 1 },
});
