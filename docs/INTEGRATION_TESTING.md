# Интеграционные тесты Forma

Команды выполняются из корня `forma-workout/` в терминале PyCharm. Активируйте виртуальное окружение проекта, чтобы команда `python` использовала тот же интерпретатор, что и PyCharm.

```bash
source venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Если окружение находится в `.venv`, используйте `source .venv/bin/activate`.

## Локальный PostgreSQL 15 и отдельная база

Команды ниже предназначены для локального Docker Desktop или локального Docker Engine. Проверьте `docker context show` и `docker compose --env-file backend/.env ps db` перед запуском. Для Compose нужен локальный `backend/.env` с заполненными `DB_USER` и `DB_PASS`. Если файла ещё нет, скопируйте `.env.example` в `backend/.env` и задайте свои локальные значения.

Для нового локального тома запустите существующий сервис так, чтобы первоначальная база называлась `forma_test`.

```bash
DB_NAME=forma_test docker compose --env-file backend/.env up -d --wait db
docker compose --env-file backend/.env port db 5432
```

Ожидаемый адрес Compose — `127.0.0.1:5434`. Если локальный сервис `db` уже работает, используйте его без перезапуска. В существующем томе переменная `DB_NAME` сама по себе базу не создаёт. Сначала посмотрите имена баз через служебную базу `postgres`.

```bash
docker compose --env-file backend/.env exec -T db sh -c \
  'psql -X -U "$POSTGRES_USER" -d postgres -Atc "SELECT datname FROM pg_database"'
```

Если `forma_test` отсутствует, создайте её. Подключение для команды создания идёт к служебной базе `postgres`.

```bash
docker compose --env-file backend/.env exec -T db sh -c \
  'createdb --maintenance-db=postgres --username="$POSTGRES_USER" --owner="$POSTGRES_USER" forma_test'
```

## Подключение и миграции

В том же терминале укажите логин и пароль локального сервиса. В примере логин `forma`. Если он отличается от `DB_USER`, замените его. Кодирование через SQLAlchemy учитывает специальные символы в пароле, который запрашивается без вывода на экран.

```bash
export FORMA_TEST_DATABASE_URL="$(python -c 'from getpass import getpass; from sqlalchemy import URL; print(URL.create("postgresql+asyncpg", username="forma", password=getpass("Local PostgreSQL password: "), host="127.0.0.1", port=5434, database="forma_test").render_as_string(hide_password=False))')"
```

Интеграционная оснастка принимает явный loopback-адрес `127.0.0.1` или `::1`, явный порт и имя базы `forma_test`. На сервере она проверяет `current_database()` и версию PostgreSQL 15 перед запуском Alembic. Параметры запроса в URL запрещены, а значения подключения для Alembic передаются из проверенного URL в отдельный процесс.

Миграции применяются автоматически при первом интеграционном тесте в каждом запуске Pytest. Для отдельного запуска миграций с той же проверкой выполните из корня:

```bash
python tests/integration/conftest.py
```

Эта команда запускает существующий `alembic upgrade head` для `forma_test`. Для каждого сценария запросы приложения выполняются через отдельную внешнюю транзакцию и SAVEPOINT. В конце сценария транзакция откатывается, а схема Alembic остаётся доступной для следующих запусков.

## Запуск из терминала PyCharm

```bash
# Все интеграционные сценарии
python -m pytest tests/integration/ -v

# Один полный сценарий работы с тренировкой
python -m pytest tests/integration/test_full_workout_flow.py::test_full_workout_flow -v

# Остановиться на первой ошибке и показать дополнительные детали
python -m pytest tests/integration/ -x -vv --tb=long -s

# Весь набор, включая интеграционные тесты при заданном URL
python -m pytest -v
```

В выводе `-v` строка вида `test_full_workout_flow.py::test_full_workout_flow FAILED` указывает файл и имя сценария. `ERROR at setup` означает сбой подключения, проверки URL или миграции до первого HTTP-запроса. При отсутствии `FORMA_TEST_DATABASE_URL` интеграционные тесты помечаются `SKIPPED`. С флагом `-rs` Pytest выводит причину пропуска. Если переменная задана, неверный URL, недоступная база или неподходящая версия PostgreSQL приводят к ошибке запуска.

Проверки прямых ограничений PostgreSQL выполняются SQL-запросами, чтобы ошибки валидации HTTP не могли заменить проверку UNIQUE, FOREIGN KEY или CHECK.
