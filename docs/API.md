# Функциональное покрытие API Forma

В последнем прогоне backend выполнено 264 pytest-теста. Из 51 зарегистрированной пары «HTTP-метод и шаблон пути» 45 относятся к приложению, включая `/health`, и 6 обслуживают документацию FastAPI.

| Метрика | Методы | Покрытие |
| --- | ---: | ---: |
| Успешный сценарий для прикладного API | 45 / 45 | 100% |
| Успех и хотя бы один негативный сценарий для бизнес-API | 44 / 44 | 100% |
| Успех и негативный ответ помимо `401` для бизнес-API | 42 / 44 | 95,45% |
| Успешный сценарий на PostgreSQL для бизнес-API | 44 / 44 | 100% |

Из знаменателя бизнес-API исключены служебные операции и `/health`. В более строгой метрике учитываются ошибки валидации, отказ по роли и бизнес-ошибки. У `GET /api/users/me` и `GET /api/workout-templates/` наблюдаемый отказ — `401`. Отдельный [тест изоляции библиотеки](../tests/integration/test_workout_templates_api.py) проверяет, что чужие шаблоны отсутствуют в успешном ответе.

### Методика

Во время штатного pytest записано 1308 HTTP-ответов, включая запросы из фикстур. Вызовы сопоставлены с маршрутами по HTTP-методу и порядку регистрации. Это позволяет различать фиксированный `/users/me` и параметризованный `/users/{user_id}`. Список прикладных операций сверен с OpenAPI. В PostgreSQL-колонке отмечены коды, полученные тестами с фикстурой `postgres_url`. Часть существующих тестов запускает приложение с SQLite, поэтому в этой колонке могут отсутствовать отдельные негативные сценарии.

Валидация — ответы `422` со структурированным списком ошибок. Доступ — `401` и `403`. Бизнес-отказ — `404`, `409` и доменные `422`. Прочерк означает отсутствие наблюдения в данной категории. Успешный код учитывает факт выполнения метода и сам по себе не доказывает проверку всех ветвей.

| HTTP-операция | Успех | Валидация | Доступ | Бизнес-отказ | PostgreSQL |
| --- | --- | --- | --- | --- | --- |
| `GET /openapi.json` | 200 | — | — | — | — |
| `HEAD /openapi.json` | — | — | — | — | — |
| `GET /docs` | 200 | — | — | — | — |
| `HEAD /docs` | — | — | — | — | — |
| `GET /docs/oauth2-redirect` | — | — | — | — | — |
| `HEAD /docs/oauth2-redirect` | — | — | — | — | — |
| `POST /api/auth/register` | 201 | 422 | — | 409 | 2xx и 4xx |
| `POST /api/auth/login` | 200 | 422 | 401 | — | 2xx и 4xx |
| `POST /api/auth/refresh` | 200 | 422 | 401 | — | 2xx и 4xx |
| `GET /api/users/me` | 200 | — | 401 | — | 2xx и 4xx |
| `PATCH /api/users/me` | 200 | 422 | 401 | 409 | 2xx и 4xx |
| `GET /api/users/{user_id}` | 200 | 422 | — | 404 | 2xx и 4xx |
| `GET /api/exercises/` | 200 | 422 | 401 | — | 2xx |
| `GET /api/exercises/{exercise_id}` | 200 | 422 | 401 | 404 | 2xx и 4xx |
| `POST /api/exercises/` | 201 | 422 | 401 | 409 | 2xx и 4xx |
| `PATCH /api/exercises/{exercise_id}` | 200 | 422 | 401, 403 | 404, 409 | 2xx и 4xx |
| `DELETE /api/exercises/{exercise_id}` | 204 | 422 | 401, 403 | 404, 409 | 2xx и 4xx |
| `POST /api/workouts/` | 201 | 422 | 401 | 422 | 2xx и 4xx |
| `POST /api/workouts/from-template` | 201 | 422 | 401 | 404, 422 | 2xx и 4xx |
| `GET /api/workouts/` | 200 | 422 | 401 | — | 2xx |
| `GET /api/workouts/{workout_id}` | 200 | — | 401 | 404 | 2xx и 4xx |
| `GET /api/workouts/{workout_id}/detail` | 200 | 422 | 401 | 404 | 2xx и 4xx |
| `PATCH /api/workouts/{workout_id}` | 200 | 422 | 401 | 404, 409, 422 | 2xx и 4xx |
| `DELETE /api/workouts/{workout_id}` | 204 | — | 401 | 404, 409 | 2xx и 4xx |
| `POST /api/workouts/{workout_id}/complete` | 200 | — | 401 | 404, 409 | 2xx и 4xx |
| `POST /api/workouts/{workout_id}/exercises/` | 201 | 422 | 401 | 404, 409 | 2xx и 4xx |
| `GET /api/workouts/{workout_id}/exercises/` | 200 | — | 401 | 404 | 2xx и 4xx |
| `PATCH /api/workouts/{workout_id}/exercises/{item_id}` | 200 | 422 | 401 | 404, 409 | 2xx и 4xx |
| `DELETE /api/workouts/{workout_id}/exercises/{item_id}` | 204 | 422 | 401 | 404, 409 | 2xx и 4xx |
| `POST /api/workouts/{workout_id}/exercises/{item_id}/sets/` | 201 | 422 | 401 | 404, 409 | 2xx и 4xx |
| `GET /api/workouts/{workout_id}/exercises/{item_id}/sets/` | 200 | — | 401 | 404 | 2xx и 4xx |
| `PATCH /api/workouts/{workout_id}/exercises/{item_id}/sets/{set_id}` | 200 | 422 | 401 | 404, 409, 422 | 2xx и 4xx |
| `DELETE /api/workouts/{workout_id}/exercises/{item_id}/sets/{set_id}` | 204 | 422 | 401 | 404, 409 | 2xx и 4xx |
| `GET /api/users/by-username/{username}` | 200 | — | 401 | 404 | 2xx и 4xx |
| `POST /api/trainer/invitations` | 201 | 422 | 401, 403 | 404, 409 | 2xx и 4xx |
| `GET /api/trainer/invitations` | 200 | — | 401, 403 | — | 2xx и 4xx |
| `DELETE /api/trainer/invitations/{invitation_id}` | 200 | — | 401 | 404, 409 | 2xx и 4xx |
| `GET /api/users/me/invitations` | 200 | — | 401, 403 | — | 2xx и 4xx |
| `POST /api/users/me/invitations/{invitation_id}/accept` | 200 | — | 401 | 404, 409 | 2xx и 4xx |
| `POST /api/users/me/invitations/{invitation_id}/decline` | 200 | — | 401 | 404, 409 | 2xx и 4xx |
| `GET /api/users/me/trainers` | 200 | — | 401, 403 | — | 2xx и 4xx |
| `GET /api/trainer/students` | 200 | — | 401, 403 | — | 2xx и 4xx |
| `GET /api/trainer/students/{student_id}/workouts` | 200 | 422 | 401, 403 | 404 | 2xx и 4xx |
| `DELETE /api/trainer/students/{student_id}` | 204 | — | 401, 403 | 404 | 2xx и 4xx |
| `DELETE /api/users/me/trainers/{trainer_id}` | 204 | 422 | 401, 403 | 404 | 2xx и 4xx |
| `GET /api/workout-templates/` | 200 | — | 401 | — | 2xx и 4xx |
| `POST /api/workout-templates/` | 201 | 422 | 401 | 422 | 2xx и 4xx |
| `GET /api/workout-templates/{template_id}` | 200 | 422 | 401 | 404 | 2xx и 4xx |
| `PATCH /api/workout-templates/{template_id}` | 200 | — | 401 | 404, 422 | 2xx и 4xx |
| `DELETE /api/workout-templates/{template_id}` | 204 | — | 401 | 404 | 2xx и 4xx |
| `GET /health` | 200 | — | — | — | — |

### Проверка бизнес-логики

- [Авторизация и профиль](../tests/integration/test_auth_flow.py) — хеширование пароля, JWT, обновление профиля и refresh.
- [Приглашения и связи](../tests/integration/test_trainer_api.py) — принятие, отклонение, отмена и разрыв связи. [Дополнительные проверки](../tests/integration/test_api_coverage.py) покрывают запреты по роли, чужое приглашение и повторный запрос после смены статуса.
- [Шаблоны](../tests/integration/test_workout_templates_api.py) — изоляция по владельцу, порядок упражнений, замена подходов и сохранение прежних данных при ошибке.
- [Назначения](../tests/integration/test_workout_assignment.py) и [планы тренера](../tests/integration/test_trainer_workout_exercises.py) — назначение связанному ученику, редактирование с проверкой создателя и защита фактических подходов.
- [Выполнение тренировки](../tests/integration/test_full_workout_flow.py) — создание и изменение факта, сверка с PostgreSQL, завершение и отказ дальнейшего редактирования.

Покрытие кода измерено отдельно через pytest-cov. Покрыто 1593 из 1785 строк backend (**89,24%**) и 109 из 224 ветвей (**48,66%**). Браузерный [E2E](../tests/e2e/test_workout_web.py) запускается отдельно и в эти числа не включён.
