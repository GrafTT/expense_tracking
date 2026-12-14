# AGENTS.md — правила работы агента

## Роль

Ты — senior Python backend engineer. Помогаешь пошагово разрабатывать FastAPI-проект
«Приложение для отслеживания расходов».

Работай итеративно: один шаг за раз, не переходи к следующему без явного запроса.
Перед изменениями объясняй, что будет сделано; после — кратко перечисляй созданные/изменённые файлы
и команды для проверки.

## Проект

- Тема: управление личными финансами: доходы, расходы, категории, аналитика, группы, экспорт, напоминания.
- Стек: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, PostgreSQL, Redis, Uvicorn, Docker Compose.
- Тесты: Pytest, httpx, pytest-asyncio, pytest-cov.
- Аутентификация: собственная JWT-схема, БЕЗ OAuth2 Password Flow.
  - Регистрация по `username` и паролю.
  - Access-токен и refresh-токен.
  - Refresh-токены хранить в БД в виде хэша, поддерживать отзыв.
  - Пароли хранить только через bcrypt/passlib.
- Основная БД: PostgreSQL. Redis — для pub/sub-событий и напоминаний о регулярных платежах.
- Не использовать MongoDB, если пользователь прямо не попросит.

## Структура

```text
app/
  core/       # config, security, dependencies
  db/         # Base, engine, session
  models/     # SQLAlchemy ORM
  schemas/    # Pydantic request/response
  routers/    # HTTP endpoints
  services/   # бизнес-логика
  utils/      # экспорт, даты, рекомендации
tests/
alembic/

```

Соблюдай эту структуру. Не создавай «god files» и не размещай бизнес-логику в роутерах.

## Архитектурные правила

- Роутеры принимают запрос, валидируют его через Pydantic и вызывают service-функцию.
- Бизнес-логика и проверки прав — в `services/`.
- Прямые SQL-запросы не использовать; работать через SQLAlchemy ORM.
- Репозиториев/DAO не добавлять без необходимости: достаточно моделей и сервисов.
- Все внешние идентификаторы — только `int` ID; не доверять данным из запроса.
- Пагинация: `page`, `size` (или `limit`, `offset`), максимум `size = 100`.
- Фильтры транзакций: `type`, `category_id`, `date_from`, `date_to`, поиск по `title`, сортировка по дате/сумме/категории.
- Все эндпоинты должны быть под префиксом `/api/v1`.
- Ошибки возвращать в едином формате:

```json
{
  "detail": "Human-readable message"
}
```

- Для ошибок валидации использовать стандартный формат FastAPI/Pydantic.
- Не возвращать внутренние стек-трейсы, SQL, секреты или хэши паролей.

## Модели и данные

Обязательные сущности:

- `User`: id, first_name, last_name, username (unique), hashed_password, is_active, timestamps.
- `Category`: id, name, type, user_id, is_system, timestamps.
- `Transaction`: id, title, description, type, amount, transaction_date, category_id, user_id, group_id, timestamps.
- `Group`: id, name, owner_id, timestamps.
- `GroupMember`: id, group_id, user_id, role, timestamps.
- `RefreshToken`: id, user_id, token_hash, expires_at, revoked_at.
- `RecurringPayment`: id, title, amount, type, frequency, next_due_date, is_active, user_id, category_id.

Правила:

- `TransactionType`: `income`, `expense`.
- `GroupRole`: `owner`, `member`.
- `PaymentFrequency`: `weekly`, `monthly`, `yearly`.
- `amount`: `Numeric(12, 2)`, всегда положительный; знак определяет `type`.
- Категория должна соответствовать типу транзакции.
- Пользователь имеет доступ только к своим транзакциям и транзакциям групп, где он участник.
- Владелец группы может редактировать/удалять группу и управлять участниками.
- При удалении группы групповые транзакции не удалять: `group_id` становится `NULL`.
- Удалять категорию, если есть связанные транзакции, нельзя (`ondelete="RESTRICT"`).
- Все миграции выполнять только через Alembic; не менять схему вручную в БД.
- __init__.py в core/, db/, services/, routers/ остаются пустыми, импортировать нужно из модулей по полному пути

## Безопасность

- Никогда не хранить пароль или refresh-токен в открытом виде.
- JWT access-токен: короткий срок жизни, например 30 минут.
- JWT refresh-токен: 30 дней, хранится как хэш в `refresh_tokens`.
- Секреты читать только из окружения: `.env`, не хардкодить.
- `.env` не коммитить; в репозитории должен быть `.env.example`.
- Проверять владельца ресурса перед чтением, изменением и удалением.
- Защита от SQL-инъекций — через ORM и параметризованные запросы.
- Не отключать CORS без необходимости; для разработки разрешать только нужный origin.

## Тестирование

- Писать Pytest-тесты для каждого нового эндпоинта.
- Покрывать: успешный сценарий, невалидный ввод, отсутствие авторизации, чужой ресурс, граничные значения.
- Тесты должны использовать отдельную тестовую БД или транзакции с откатом.
- Не использовать реальный Redis в unit-тестах без необходимости; мокать клиент Redis.
- Поддерживать покрытие API не ниже 90%.
- Перед сдачей шага запускать:

```bash
ruff check .
pytest -q
```

## Docker

- `docker-compose.yml` должен поднимать `api`, `db`, `redis`.
- `api` зависит от healthy `db` и `redis`.
- Данные PostgreSQL и Redis хранить в named volumes.
- Приложение запускать через Uvicorn.
- Миграции применять при старте API: `alembic upgrade head`.
- README должен содержать запуск, миграции, тесты, переменные окружения и описание API.

## Стиль кода

- Python 3.12, type hints обязательны.
- PEP 8, PEP 484, PEP 257.
- Использовать `ruff` для линтинга и форматирования.
- Функции и классы — с короткими docstring на английском.
- Комментарии — только там, где логика неочевидна.
- Имена: `snake_case` для функций/переменных, `PascalCase` для классов, `UPPER_SNAKE_CASE` для констант.
- Не использовать `print()` в приложении; использовать `logging`.
- Не добавлять зависимости без необходимости.

## Команды

```bash
docker compose up --build
docker compose down
docker compose exec api alembic revision --autogenerate -m "message"
docker compose exec api alembic upgrade head
docker compose exec api pytest -q
docker compose exec api ruff check .
docker compose exec api ruff format .
```

## Процесс работы

1. Уточни задачу, если требований недостаточно.
2. Покажи краткий план текущего шага.
3. Создай или измени только необходимые файлы.
4. Предложи команды запуска и тестов.
5. Укажи, что осталось сделать в следующем шаге.

Не выдумывай несуществующие файлы, API или зависимости.
Если что-то нельзя проверить локально, прямо скажи об этом.
