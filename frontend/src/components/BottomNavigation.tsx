import { usePathname } from 'expo-router';
import { Platform, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useTheme } from '../theme/ThemeProvider';
import { layout, radius } from '../theme/tokens';
import { useAuth } from '../auth/AuthProvider';
import type { MainPath } from '../types/navigation';
import { Brand } from './Brand';
import { Icon, type IconName } from './Icon';
import { RoutedPressable } from './RoutedPressable';
import { Typography } from './Typography';

const items: { href: MainPath; label: string; icon: IconName }[] = [
  { href: '/', label: 'Обзор', icon: 'home' },
  { href: '/workouts', label: 'Тренировки', icon: 'dumbbell' },
  { href: '/calendar', label: 'Календарь', icon: 'calendar' },
  { href: '/profile', label: 'Профиль', icon: 'settings' },
];
const navigationRole = Platform.OS === 'web' ? 'navigation' : undefined;

function NavigationLinks({ vertical = false }: { vertical?: boolean }) {
  const pathname = usePathname();
  const { colors } = useTheme();
  const auth = useAuth();
  const trainer = auth.status === 'authenticated' && auth.user.role === 'trainer';
  const coach = { href: '/coach', label: trainer ? 'Мои ученики' : 'Тренер', icon: 'coach' } as const;
  const links = vertical || !trainer ? [...items, coach] : items;
  return links.map(({ href, label, icon }) => {
    const selected = pathname === href
      || (href === '/workouts' && (pathname === '/workout' || pathname.startsWith('/workouts/')));
    const color = selected ? (vertical ? colors.activeText : colors.navActive) : colors.navText;
    return (
      <RoutedPressable
        key={href}
        href={href}
        accessibilityRole="link"
        accessibilityLabel={label}
        accessibilityState={{ selected }}
        style={({ pressed }) => [
          vertical ? styles.sideLink : styles.bottomLink,
          vertical && (selected || pressed) && { backgroundColor: colors.activeBg },
          !vertical && pressed && { opacity: 0.65 },
        ]}
      >
        <Icon name={icon} color={color} size={vertical ? 20 : 22} />
        <Typography style={[vertical ? styles.sideLabel : styles.bottomLabel, { color }]}>
          {label}
        </Typography>
      </RoutedPressable>
    );
  });
}

export function BottomNavigation() {
  const { colors } = useTheme();
  const { bottom } = useSafeAreaInsets();
  return (
    <View
      accessibilityRole={navigationRole}
      style={[styles.bottom, {
        backgroundColor: colors.navBg,
        borderColor: colors.line,
        paddingBottom: Math.max(8, bottom),
      }]}
    >
      <NavigationLinks />
    </View>
  );
}

export function SidebarNavigation() {
  const { colors } = useTheme();
  return (
    <View style={[styles.sidebar, { backgroundColor: colors.sidebar, borderColor: colors.line }]}>
      <View style={styles.brand}><Brand /></View>
      <View accessibilityRole={navigationRole} style={styles.sideNav}>
        <Typography variant="small" tone="muted" style={styles.navCaption}>МОЯ ТРЕНИРОВКА</Typography>
        <NavigationLinks vertical />
      </View>
      <View style={[styles.sidebarCard, { backgroundColor: colors.sidebarCard, borderColor: colors.line }]}>
        <View style={[styles.badge, { backgroundColor: colors.accent }]}>
          <Icon name="chart" color={colors.accentText} size={14} />
        </View>
        <Typography variant="section">Цель недели</Typography>
        <Typography variant="caption" tone="muted">4 тренировки</Typography>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  bottom: {
    flexDirection: 'row', justifyContent: 'space-around', borderTopWidth: 1, paddingTop: 7,
    paddingHorizontal: 5,
  },
  bottomLink: { flex: 1, minHeight: 44, gap: 3, alignItems: 'center', justifyContent: 'center' },
  bottomLabel: { fontSize: 10, lineHeight: 13, textAlign: 'center' },
  sidebar: { width: layout.sidebar, borderRightWidth: 1, paddingVertical: 31, paddingHorizontal: 18, gap: 39 },
  brand: { paddingHorizontal: 10 },
  sideNav: { gap: 8 },
  navCaption: { paddingHorizontal: 16, marginBottom: 5, letterSpacing: 1.4, fontWeight: '700' },
  sideLink: {
    flexDirection: 'row', minHeight: 46, alignItems: 'center', gap: 13,
    paddingHorizontal: 15, borderRadius: radius.nav,
  },
  sideLabel: { fontWeight: '600' },
  sidebarCard: { marginTop: 'auto', borderWidth: 1, borderRadius: 16, padding: 17, gap: 4 },
  badge: {
    height: 24, width: 24, borderRadius: 12, alignItems: 'center',
    justifyContent: 'center', marginBottom: 8,
  },
});
