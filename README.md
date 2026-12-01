# Forma

Backend на FastAPI с PostgreSQL, асинхронным SQLAlchemy и миграциями Alembic. Текущий API поддерживает регистрацию, JWT-вход, обновление токенов и профили пользователей. Старый интерфейс в `frontend/` по-прежнему обращается к удалённым маршрутам и потребует отдельной адаптации к новому API.

## Локальный запуск API

Нужны Python 3.11+ и отдельная локальная база PostgreSQL 15. Выполняйте команды из корня репозитория.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example backend/.env
python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Укажите в `backend/.env` пароль PostgreSQL в `DB_PASS` и сгенерированный ключ в `JWT_SECRET_KEY`. Проверьте адрес и порт БД. Для локального Swagger укажите `DEBUG=true` и запускайте API на loopback-адресе. Если переменная окружения `PUBLIC_URL` задана, её адрес также должен быть локальным. Для запуска сервиса `db` из Compose передайте `--env-file backend/.env`.

```bash
alembic -c backend/alembic.ini upgrade head
uvicorn backend.main:app --reload
```

Проверка процесса доступна по `GET /health`, описание API — по `/openapi.json`. Для запросов с другого origin задайте `CORS_ORIGINS` как JSON-список разрешённых адресов.

## Тесты

```bash
pip install -r requirements-dev.txt
pytest -q
```

Тесты Auth/Users подменяют подключение к PostgreSQL изолированной временной SQLite-базой.
