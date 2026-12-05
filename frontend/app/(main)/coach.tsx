import { useState } from 'react';
import { View } from 'react-native';
import { useAuth } from '../../src/auth/AuthProvider';
import { Button } from '../../src/components/Button';
import { Card } from '../../src/components/Card';
import { EmptyState } from '../../src/components/EmptyState';
import { Header } from '../../src/components/Header';
import { Screen } from '../../src/components/Screen';
import { workoutStyles } from '../../src/workouts/ui';

export default function CoachScreen() {
  const auth = useAuth();
  const trainer = auth.status === 'authenticated' && auth.user.role === 'trainer';
  const tabs = trainer ? ['Все', 'Приглашения'] : ['Мой тренер', 'Найти тренера', 'Приглашения'];
  const [selected, setSelected] = useState(0);
  return (
    <Screen>
      <Header title={trainer ? 'Мои ученики' : 'Тренер'} />
      <Card style={workoutStyles.fields}>
        <View style={workoutStyles.row}>
          {tabs.map((label, index) => (
            <Button key={label} label={label} variant={index === selected ? 'primary' : 'secondary'}
              onPress={() => setSelected(index)} />
          ))}
        </View>
        <EmptyState title={tabs[selected]} message="Связь тренеров с учениками появится в следующей версии." />
      </Card>
    </Screen>
  );
}
