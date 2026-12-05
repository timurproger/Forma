import { Typography } from './Typography';
import { useTheme } from '../theme/ThemeProvider';

export function FormMessage({ message, error = true }: { message?: string; error?: boolean }) {
  const { mode, colors } = useTheme();
  if (!message) return null;
  return (
    <Typography
      variant="caption"
      accessibilityLiveRegion="polite"
      style={{ color: error ? (mode === 'dark' ? '#ffabb3' : '#b3394f') : colors.highlight }}
    >
      {message}
    </Typography>
  );
}
