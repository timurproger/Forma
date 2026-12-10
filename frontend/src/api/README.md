# HTTP-клиент

`ApiClient` берёт origin FastAPI из `EXPO_PUBLIC_API_URL`, синхронизирует refresh и повторяет запрос после успешного обновления токенов. Общий построитель URL добавляет `/api`. Передавайте пути вроде `/auth/login` и `/workouts/` с завершающим слешем там, где его ожидает FastAPI.
