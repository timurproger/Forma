# Разработка фронтенда Forma

Expo-приложение находится в `frontend/`. Expo Router использует общее дерево экранов для iOS, Android и Web. Исходные HTML, CSS, JavaScript и иллюстрации упражнений остаются в `frontend/static/` как референс.

## Подготовка

Требуется Node.js 22.13+ из ветки 22.x или более новая поддерживаемая LTS-версия. Проект использует Expo SDK 58, React Native 0.88, React 19.3 и React Native Web 0.21. Матрица платформ и версий приведена в [документации Expo SDK](https://docs.expo.dev/versions/latest/).

Выполните из корня репозитория:

```bash
npm --prefix frontend ci
```

## Локальный API и настройки Expo

Для рабочего входа нужен запущенный FastAPI с локальной PostgreSQL. Из корня репозитория активируйте Python-окружение и установите зависимости backend.

```bash
source venv/bin/activate
python -m pip install -r backend/requirements.txt
```

Если локального `backend/.env` ещё нет, скопируйте корневой `.env.example`. Задайте локальный `DB_PASS` и сгенерированный `JWT_SECRET_KEY` для FastAPI. Сохраните тот же ключ между перезапусками, чтобы прежние сессии оставались действительными.

```bash
cp .env.example backend/.env  # Только если файла ещё нет
python -c 'import secrets; print(secrets.token_urlsafe(48))'
docker compose --env-file backend/.env up -d --wait db
python -m alembic -c backend/alembic.ini upgrade head
CORS_ORIGINS='["http://localhost:3000","http://127.0.0.1:3000"]' \
  python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Перед применением миграций проверьте, что настройки указывают на вашу локальную БД. Для диагностики подключения откройте `http://127.0.0.1:8000/health`. Если запускаете Web с другим портом или адресом, добавьте его точный origin в `CORS_ORIGINS` и перезапустите FastAPI.

В `frontend/.env.local` задайте `EXPO_PUBLIC_API_URL`. Шаблон есть в `frontend/.env.example`. Указывайте только origin FastAPI. Префикс `/api/v1` добавляется клиентом. Expo встраивает эту переменную в публичный bundle, поэтому храните в ней только адрес API. После изменения перезапустите Metro или пересоберите Web. Значение можно задать и для одной команды.

| Где запущен клиент | Адрес API в локальной разработке |
| --- | --- |
| Web на компьютере с API | `http://127.0.0.1:8000` |
| iOS Simulator на Mac с API | `http://127.0.0.1:8000` |
| Стандартный Android Emulator | `http://10.0.2.2:8000` |
| Реальный телефон в той же сети | LAN-адрес компьютера с API, например `http://192.168.1.42:8000` |

Для реального телефона запустите FastAPI с `--host 0.0.0.0` и разрешите вход на порт 8000 в локальном брандмауэре. Телефон и компьютер должны быть в одной доверенной сети. Для передачи реальных учётных данных используйте HTTPS с доверенным сертификатом. Откройте QR-код Expo после запуска с нужным адресом.

## Запуск Expo из корня

```bash
# Web с origin, разрешённым указанной выше конфигурацией CORS
EXPO_PUBLIC_API_URL=http://127.0.0.1:8000 npm --prefix frontend run web -- --port 3000

# iOS Simulator. DEVELOPER_DIR нужен, если выбраны только Command Line Tools.
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer \
  EXPO_PUBLIC_API_URL=http://127.0.0.1:8000 npm --prefix frontend run ios

# Android Emulator должен быть запущен и отображаться в adb devices
EXPO_PUBLIC_API_URL=http://10.0.2.2:8000 npm --prefix frontend run android

# Expo Go на телефоне. Подставьте LAN-адрес своего компьютера.
EXPO_PUBLIC_API_URL=http://192.168.1.42:8000 npm --prefix frontend start
```

Для iOS Simulator нужен Xcode с установленной средой iOS. Для Android установите Android Studio и создайте Android Virtual Device. Команды выше используют Expo Go и managed workflow.

## Проверка сессии и профиля

1. Откройте «Регистрация». Заполните имя, email, пароль и подтверждение, выберите роль и уровень. После создания аккаунта приложение откроет форму входа.
2. Войдите с новым email и паролем. На главной откройте «Профиль» и сохраните новое имя или уровень.
3. Перезагрузите страницу Web в той же вкладке или перезапустите приложение на iOS или Android. Приложение проверит сохранённую сессию до показа защищённого экрана.
4. Чтобы проверить refresh быстрее, запустите локальный FastAPI с `JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1`. Войдите, подождите чуть больше минуты и перезагрузите вкладку с профилем. В Network браузера видны `401` от первого `GET /api/v1/users/me`, успешный `POST /api/v1/auth/refresh` и повторный запрос профиля. Оставьте заголовки и тела запросов с токенами приватными.
5. Нажмите «Выйти из аккаунта». После возврата на вход попробуйте открыть `/profile` напрямую. Приложение снова направит на вход.

На iOS и Android токены лежат в Expo SecureStore. На loopback-адресах Web для локальной разработки используется `sessionStorage` текущей вкладки. Оно переживает перезагрузку страницы и очищается при выходе. На остальных Web-адресах токены живут только в памяти и теряются при перезагрузке. `sessionStorage` доступен JavaScript и уязвим к XSS. Это временная схема для разработки. Для production Web нужна отдельная договорённость с backend о сессии через HttpOnly cookie и защите запросов. Пароль остаётся только в состоянии формы и передаётся FastAPI при отправке.

## Проверки

```bash
npm --prefix frontend test
npm --prefix frontend run typecheck
EXPO_PUBLIC_API_URL=http://127.0.0.1:8000 npm --prefix frontend run build:web
```

Web-экспорт помещается в `frontend/dist/`. Unit-тесты проверяют вход, восстановление, обновление токенов, гонки при параллельных запросах, очистку сессии и обработку сетевых ошибок. Календарь и тренировочные экраны остаются интерфейсом первого этапа.
