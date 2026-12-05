import { useViewportWidth } from '../../src/theme/useViewportWidth';
import { Redirect, Slot } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '../../src/auth/AuthProvider';
import { SessionLoading } from '../../src/components/SessionLoading';
import { BottomNavigation, SidebarNavigation } from '../../src/components/BottomNavigation';
import { useTheme } from '../../src/theme/ThemeProvider';
import { layout } from '../../src/theme/tokens';

export default function MainLayout() {
  const width = useViewportWidth();
  const { colors } = useTheme();
  const desktop = width >= layout.desktop;
  const auth = useAuth();

  if (auth.status === 'loading') return <SessionLoading />;
  if (auth.status === 'unauthenticated') return <Redirect href="/login" />;

  return (
    <SafeAreaView
      edges={desktop ? ['top', 'left', 'right', 'bottom'] : ['top', 'left', 'right']}
      style={[styles.shell, { backgroundColor: colors.background }, desktop && styles.desktop]}
    >
      {desktop && <SidebarNavigation />}
      <View style={styles.page}><Slot /></View>
      {!desktop && <BottomNavigation />}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  shell: { flex: 1 },
  desktop: { flexDirection: 'row' },
  page: { flex: 1, minWidth: 0 },
});
