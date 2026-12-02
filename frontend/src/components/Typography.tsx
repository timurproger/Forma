import { Text, type TextProps } from 'react-native';
import { useTheme } from '../theme/ThemeProvider';
import { systemFont, typography } from '../theme/tokens';

type Props = TextProps & {
  variant?: keyof typeof typography;
  tone?: 'text' | 'muted' | 'highlight' | 'link';
};

export function Typography({
  variant = 'body', tone = 'text', style, ...props
}: Props) {
  const { colors } = useTheme();
  return <Text {...props} style={[
    { color: colors[tone], fontFamily: systemFont }, typography[variant], style,
  ]} />;
}
