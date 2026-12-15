Скопируйте всё, что ниже, в `README.md` целиком (от `# Expense Tracker API` до последней строки):

# Expense Tracker API

[![Python](https://img.shields.io/badge/Python-3.13-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-blue)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-blue)](https://www.postgresql.org/)

Бэкенд приложения для учёта личных финансов. Пользователи фиксируют доходы и
расходы по категориям, смотрят аналитику по категориям и периодам, объединяются
в группы (например, семейный бюджет), экспортируют данные в CSV/XLSX и получают
напоминания о регулярных платежах.

Проект выполнен как итоговое задание по курсу «Разработка веб-сервисов и приложений».

**Репозиторий:** https://github.com/your-username/expense-tracker

**Примечание по ИИ-функциям:** Учёт доходов реализован. Генерация персональных
финансовых рекомендаций не реализована — по условию задания ИИ-функции не входят
в обязательные требования.

## Возможности

- Регистрация и вход по логину и паролю, JWT: access- и refresh-токены, обновление токена, выход, смена пароля.
- Категории доходов и расходов. Транзакции: создание, чтение, изменение, удаление.
- Пагинация, фильтры по типу, категории, датам и названию, сортировка по дате, сумме и категории.
- Группы: участники и роли, общие транзакции, аналитика по группе.
- Аналитика: баланс, суммы по категориям и периодам (день, неделя, месяц), данные для круговой диаграммы.
- Учёт доходов: тип `income` участвует в балансе и во всей аналитике.
- Экспорт транзакций в CSV и XLSX с теми же фильтрами.
- Регулярные платежи с напоминаниями: Redis (таймеры и pub/sub), воркер, WebSocket-уведомления.

## Технологии

| Назначение | Инструмент |
|---|---|
| Язык и фреймворк | Python 3.13, FastAPI, Uvicorn |
| Валидация | Pydantic v2 |
| База данных | PostgreSQL 17, SQLAlchemy 2 (ORM), Alembic (миграции) |
| Таймеры и pub/sub | Redis 7 |
| Тесты | Pytest, httpx, pytest-cov, fakeredis |
| Качество кода | Ruff |
| Развёртывание | Docker, Docker Compose |

## Быстрый старт

Требуется Docker Desktop (на Windows 11 с WSL 2).

```bash
Секреты и пароли носят временный характер для учебного проекта. В продакшене нужн оиспользовать реальные
cp .env.example .env          # PowerShell: Copy-Item .env.example .env
docker compose up --build
```

После запуска доступны:

- Swagger UI: http://localhost:8000/docs
- Проверка работоспособности: http://localhost:8000/api/v1/health
- Frontend: http://localhost:3000
- PostgreSQL с хоста: `localhost`, порт из `POSTGRES_PORT` в `.env`, БД `expense_tracker`
- Redis с хоста: `localhost`, порт из `REDIS_PORT` в `.env`

Миграции применяются автоматически при старте контейнера `api`. Контейнер `worker`
ждёт готовности `api`, затем запускает обработку напоминаний.

Остановка: `docker compose down`. Полный сброс данных: `docker compose down -v`.

## Frontend

Frontend реализует базовую CRUD-функциональность (транзакции, категории, группы).
Страница аналитики и графики не реализована: эндпоинты `GET /analytics/chart` и
`GET /groups/{id}/analytics/chart` возвращают данные в формате JSON, подходящем
для построения диаграмм.

Локальный запуск без Docker:

```bash
cd frontend
npm install
VITE_API_URL=http://localhost:8000/api/v1 npm run dev
```

`VITE_API_URL` должен указывать на адрес API, доступный из браузера; адрес
`http://api:8000` работает только из сети контейнеров.

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `APP_PORT` | Порт API на хосте |
| `DATABASE_URL` | Строка подключения SQLAlchemy |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT` | Параметры PostgreSQL |
| `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB` | Подключение к Redis |
| `JWT_SECRET_KEY` | Секрет подписи JWT (длинная случайная строка) |
| `JWT_ALGORITHM` | Алгоритм подписи, по умолчанию `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Срок жизни access-токена |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Срок жизни refresh-токена |

Файл `.env` не хранится в репозитории, шаблон лежит в `.env.example`.

## Структура проекта

```text
app/
  api/            HTTP-эндпоинты
    __init__.py
    analytics.py
    auth.py
    categories.py
    export.py
    groups.py
    health.py
    notifications.py
    recurring.py
    transactions.py
    users.py
    ws.py
  core/           настройки, безопасность (JWT, хэши), зависимости
    __init__.py
    config.py
    dependencies.py
    redis_client.py
    security.py
  db/             базовый класс моделей, engine, сессии
    __init__.py
    base.py
    session.py
  models/         SQLAlchemy-модели
    __init__.py
    category.py
    group.py
    recurring_payment.py
    refresh_token.py
    transaction.py
    user.py
  schemas/        Pydantic-схемы запросов и ответов
    __init__.py
    analytics.py
    auth.py
    category.py
    common.py
    group.py
    recurring.py
    transaction.py
    user.py
  services/       бизнес-логика и проверки прав
    __init__.py
    analytics_service.py
    auth_service.py
    category_service.py
    event_service.py
    export_service.py
    group_service.py
    recurring_service.py
    reminder_service.py
    transaction_service.py
  utils/          вспомогательные функции
    __init__.py
    dates.py
  main.py         точка входа FastAPI
  worker.py       воркер напоминаний
alembic/          миграции базы данных
alembic.ini       конфигурация Alembic
tests/            модульные и интеграционные тесты
  conftest.py
  helpers.py
  test_analytics.py
  test_auth.py
  test_auth_flow.py
  test_auth_negative.py
  test_categories.py
  test_crud.py
  test_dates.py
  test_export.py
  test_groups.py
  test_recurring.py
  test_transactions.py
  test_ws.py
examples/
  e2e/            сквозные тесты (End-to-End)
    __init__.py
    conftest.py
    helpers.py
    test_e2e_user_journey.py
frontend/         React-приложение
  Dockerfile
  index.html
  package.json
  tsconfig.json
  tailwind.config.js
  vite.config.ts
  .eslintrc.json
  src/
    App.tsx
    AppRoutes.tsx
    main.tsx
    types.ts
    index.css
    vite-env.d.ts
    components/
      Login.tsx
      Register.tsx
      Profile.tsx
      AddTransaction.tsx
      TransactionList.tsx
      EditTransaction.tsx
      CategoryForm.tsx
      CategoryList.tsx
      GroupForm.tsx
      GroupList.tsx
      TransactionsPage.tsx
    services/
      api.ts
.env.example      пример переменных окружения
.gitignore        файлы, которые не коммитятся
.dockerignore
requirements.txt
ruff.toml         конфигурация ruff
pytest.ini        конфигурация pytest
docker-compose.yml  конфигурация Docker Compose
Dockerfile        образ API
README.md         этот файл
```

Роутеры в `app/api/` только принимают запрос и вызывают сервис. Бизнес-логика,
проверка владельца ресурса и членства в группе находятся в `app/services/`.

Модульные тесты (`tests/`) покрывают API и бизнес-логику. Сквозные тесты
(`examples/e2e/`) запускаются против живого Docker Compose (api, db, redis,
worker) и проверяют полный пользовательский путь через HTTP API. Они используют
PostgreSQL, а не SQLite, и применяются для проверки развёртывания и миграций.

## Модель данных (ERD)

```mermaid
erDiagram
    users ||--o{ categories : "owns"
    users ||--o{ transactions : "creates"
    users ||--o{ refresh_tokens : "has"
    users ||--o{ groups : "owns"
    users ||--o{ group_members : "joins"
    users ||--o{ recurring_payments : "schedules"
    groups ||--o{ group_members : "has"
    groups |o--o{ transactions : "contains"
    categories ||--o{ transactions : "classifies"
    categories ||--o{ recurring_payments : "classifies"

    users {
        int id PK
        string first_name
        string last_name
        string username UK
        string hashed_password
        boolean is_active
        datetime created_at
        datetime updated_at
    }
    refresh_tokens {
        int id PK
        int user_id FK
        string token_hash UK
        datetime expires_at
        datetime revoked_at "nullable"
    }
    categories {
        int id PK
        int user_id FK
        string name
        enum type "income | expense"
        boolean is_system
        datetime created_at
        datetime updated_at
    }
    transactions {
        int id PK
        int user_id FK
        int category_id FK
        int group_id FK "nullable"
        string title
        text description "nullable"
        enum type "income | expense"
        decimal amount "NUMERIC 12,2 and > 0"
        date transaction_date
        datetime created_at
        datetime updated_at
    }
    groups {
        int id PK
        int owner_id FK
        string name
        datetime created_at
        datetime updated_at
    }
    group_members {
        int id PK
        int group_id FK
        int user_id FK
        enum role "owner | member"
        datetime created_at
        datetime updated_at
    }
    recurring_payments {
        int id PK
        int user_id FK
        int category_id FK
        string title
        decimal amount "NUMERIC 12,2"
        enum type "income | expense"
        enum frequency "weekly | monthly | yearly"
        date next_due_date
        int remind_days_before "0..30"
        boolean is_active
        datetime created_at
        datetime updated_at
    }
```

### Обоснование модели

- Каждая таблица имеет суррогатный первичный ключ, а неключевые атрибуты зависят только от него. Повторяющиеся группы значений вынесены в отдельные таблицы.
- Связь «многие ко многим» между пользователями и группами реализована таблицей `group_members` с уникальным ограничением `(group_id, user_id)`.
- Категории вынесены из транзакций: название хранится один раз и меняется в одном месте. Уникальность категории: `(user_id, name, type)`.
- Поле `type` в `transactions` и `recurring_payments` дублирует `categories.type`. Это осознанное отступление от 3НФ: поле требуется по ТЗ, а совпадение типов проверяется в сервисном слое.
- Суммы хранятся как `NUMERIC(12,2)` и всегда положительны, а знак задаёт `type`. Так нет ошибок округления и неоднозначности знака.
- Политики внешних ключей: `CASCADE` для данных пользователя, `RESTRICT` для категорий с транзакциями, `SET NULL` для `transactions.group_id` при удалении группы (транзакции остаются у авторов).
- Индексы: `users.username` (уникальный), `transactions.transaction_date`, `transactions.user_id`, `transactions.group_id`, `refresh_tokens.token_hash` (уникальный), `recurring_payments.next_due_date`.
- **Дублирование владельца**: `groups.owner_id` и `group_members` с `role = "owner"` содержат одинаковую информацию. Это сделано для производительности: поиск владельца без джойна и проверка членства в одной таблице. При создании группы владелец автоматически добавляется в `group_members` с ролью `owner`; отдельного эндпоинта передачи владения нет.

## Права доступа

| Ресурс | Кто что может |
|---|---|
| Категории, регулярные платежи | Только владелец, чужие ресурсы возвращают 404 |
| Личные транзакции | Только владелец |
| Групповые транзакции | Читают все участники группы, изменяет и удаляет только автор (остальным 403) |
| Группа | Читают участники, переименовывает, удаляет и управляет составом владелец |
| Аналитика группы | Любой участник; для не участника ответ 404 |

## API (префикс `/api/v1`)

| Раздел | Эндпоинты |
|---|---|
| Health | `GET /health` |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout` |
| Users | `GET /users/my_profile`, `PATCH /users/my_profile/password` |
| Categories | `POST /categories`, `GET /categories`, `GET/PATCH/DELETE /categories/{id}` |
| Transactions | `POST /transactions`, `GET /transactions`, `GET/PATCH/DELETE /transactions/{id}` |
| Groups | `POST /groups`, `GET /groups`, `GET/PATCH/DELETE /groups/{id}`, `POST /groups/{id}/members`, `DELETE /groups/{id}/members/{user_id}` |
| Analytics (личная) | `GET /analytics/summary`, `/analytics/by-category`, `/analytics/by-period`, `/analytics/chart` |
| Analytics (группа) | `GET /groups/{id}/analytics/summary`, `/by-category`, `/by-period`, `/chart` |
| Export | `GET /export/transactions?format=csv\|xlsx` |
| Recurring | `POST/GET /recurring-payments`, `GET /recurring-payments/upcoming`, `GET/PATCH/DELETE /recurring-payments/{id}`, `POST /recurring-payments/{id}/pay` |
| Notifications | `GET /notifications`, `DELETE /notifications`, WebSocket `/ws/notifications?token=<access>` |

Параметры списка транзакций: `type`, `category_id`, `date_from`, `date_to`, `search`,
`sort_by` (`date` | `amount` | `category`), `sort_order` (`asc` | `desc`), `page`, `size` (1–100).
Параметры аналитики: `date_from`, `date_to`, `type` (для категорий и диаграммы),
`group_by` (`day` | `week` | `month`) для периодов.

## Redis

- **Pub/sub.** События транзакций и напоминания публикуются в каналы `user:{id}:events` и
  `user:{id}:reminders`. WebSocket пересылает их клиенту в реальном времени.
- **Таймеры.** Sorted set `reminders:schedule`: score — время напоминания, member — id платежа.
  Воркер раз в 30 секунд забирает сработавшие записи.
- **Хранение уведомлений.** Pub/sub не хранит сообщения для отключённых подписчиков, поэтому
  напоминания дополнительно записываются в список `notifications:{id}` (до 100 штук).
- При старте воркер заново расставляет таймеры для всех активных платежей, поэтому
  потеря данных Redis не приводит к потере напоминаний.

## Безопасность

- Пароли хранятся только как bcrypt-хэши. Refresh-токены хранятся как SHA-256-хэши и могут быть отозваны.
- Смена пароля отзывает все refresh-токены пользователя.
- Access- и refresh-токены различаются полем `type`: один не принимается вместо другого.
- Все запросы к БД выполняются через ORM с параметрами, что защищает от SQL-инъекций.
- В экспорте значения, начинающиеся с `=`, `+`, `-`, `@`, экранируются от выполнения как формулы.
- Логины регистронезависимы (`Ivan` и `ivan` — один пользователь).

## Автоматические тесты

```bash
docker compose exec api pytest -q
docker compose exec api pytest --cov=app/api --cov-report=term-missing --cov-fail-under=90 -q
docker compose exec api pytest --cov=app --cov-report=term-missing -q
docker compose exec api ruff check .
docker compose exec api ruff format --check .
```

Тесты запускаются в контейнере на отдельной БД `expense_tracker_test`: она создаётся
автоматически, а таблицы очищаются перед каждым тестом. Redis подменяется на fakeredis.

| Слой | Покрытие | Команда |
|---|---|---|
| `app/api` | 92% | `pytest --cov=app/api --cov-report=term-missing --cov-fail-under=90 -q` |
| `app` целиком | 83% | `pytest --cov=app --cov-report=term-missing -q` |

Покрытие методов API (`app/api`) — 92%, порог 90% пройден. Общее покрытие пакета
`app` — 83%: сервисный слой покрыт частично (`auth_service` — 54%,
`category_service` — 54%, `group_service` — 57%, остальные сервисы — 70–89%).
Непокрытые строки — в основном ветки ошибок и исключительные ситуации.
Файл `app/worker.py` в отчёт покрытия не входит; логика обработки напоминаний
находится в `app/services/reminder_service.py`.

| Файл | Что проверяет |
|---|---|
| `tests/test_auth.py`, `tests/test_auth_flow.py` | Регистрация, вход, refresh, выход, смена пароля, типы токенов |
| `tests/test_auth_negative.py` | Дубликат логина, неверный пароль, мусорный refresh-токен |
| `tests/test_categories.py`, `tests/test_crud.py` | CRUD категорий и транзакций, конфликты, изоляция пользователей, фильтры, сортировка, пагинация |
| `tests/test_groups.py` | Жизненный цикл группы, роли, права участника и посторонних |
| `tests/test_analytics.py` | Баланс, категории, периоды, диаграмма, аналитика группы |
| `tests/test_recurring.py`, `tests/test_dates.py` | Регулярные платежи, таймеры Redis, напоминания, расчёт дат |
| `tests/test_export.py` | CSV и XLSX, фильтры, защита от формул |
| `tests/test_transactions.py` | Создание, валидация, фильтрация транзакций |
| `tests/test_ws.py` | WebSocket-соединения, события, напоминания, отклонение по неверному токену |
| `examples/e2e/test_e2e_user_journey.py` | Полный пользовательский путь через HTTP API (e2e) против Docker Compose |

## Сквозные тест-кейсы (ручная проверка)

Автоматические сквозные тесты находятся в `examples/e2e/test_e2e_user_journey.py`.
Запуск: `docker compose exec api pytest -v examples/e2e/test_e2e_user_journey.py`

Проверяются вручную через curl или Swagger UI (http://localhost:8000/docs). Перед началом
выполните `docker compose down -v && docker compose up --build`.

### E2E-1. Регистрация и вход

| Шаг | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `POST /auth/register`: `ivan`, пароль `StrongPass123`, имя и фамилия | 201, в ответе нет пароля и хэша |
| 2 | Повторить регистрацию с логином `IVAN` | 409 |
| 3 | Регистрация с паролем `short` | 422 |
| 4 | `POST /auth/login` с неверным паролем | 401 |
| 5 | `POST /auth/login` с верными данными | 200, `access_token` и `refresh_token` |
| 6 | `GET /users/my_profile` без токена | 401 |
| 7 | `GET /users/my_profile` с токеном | 200, `username = ivan` |

### E2E-2. Токены и смена пароля

| Шаг | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `POST /auth/refresh` с `refresh_token` | 200, новый `access_token` |
| 2 | `POST /auth/refresh`, передав вместо refresh значение access-токена | 401 |
| 3 | `POST /auth/logout` с `refresh_token` | 204 |
| 4 | `POST /auth/refresh` с тем же токеном | 401 |
| 5 | Войти заново, `PATCH /users/my_profile/password`: неверный текущий пароль | 400 |
| 6 | То же с новым паролем, равным текущему | 400 |
| 7 | То же с корректными данными (`NewStrong456`) | 204 |
| 8 | Вход со старым паролем / с новым | 401 / 200 |
| 9 | `POST /auth/refresh` со старым refresh-токеном | 401 |

### E2E-3. Категории и транзакции

Входные данные: категории `Food` (expense) и `Salary` (income).

| Шаг | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `POST /categories`: `Food`, `expense`; `Salary`, `income` | 201 оба |
| 2 | Повторить создание `Food` | 409 |
| 3 | `POST /transactions`: `Lunch`, expense, `300.00`, `2026-11-10`, `Food` | 201 |
| 4 | `Dinner`, expense, `700.00`, `2026-11-11`, `Food` | 201 |
| 5 | `Pay`, income, `5000.00`, `2026-11-12`, `Salary` | 201 |
| 6 | Транзакция с суммой `0` или `1.234` | 422 |
| 7 | Расход с категорией `Salary` | 400 |
| 8 | `PATCH /transactions/{id}` для `Lunch`: `title = Breakfast` | 200 |
| 9 | `PATCH /categories/{Food}`: `type = income` | 409 (в категории есть транзакции) |
| 10 | `DELETE /categories/{Food}` | 409 |
| 11 | `DELETE /transactions/{Lunch}`, затем `GET` той же | 204, затем 404 |

### E2E-4. Список: фильтры, сортировка, пагинация

Данные из E2E-3 (после шагов 3–5, без удаления).

| Запрос | Ожидаемый результат |
|---|---|
| `GET /transactions` | `total = 3`, первой идёт `Pay` (сортировка по дате по убыванию) |
| `?sort_by=amount&sort_order=asc` | Суммы 300, 700, 5000 |
| `?type=income` | `total = 1` |
| `?category_id={Food}` | `total = 2` |
| `?date_from=2026-11-11&date_to=2026-11-11` | `total = 1` (`Dinner`) |
| `?search=lun` | `total = 1` (`Lunch`) |
| `?size=2&page=2` | 1 элемент, `pages = 2` |
| `?size=101`, `?page=0`, `?sort_by=title` | 422 |

### E2E-5. Аналитика

Данные из E2E-3.

| Запрос | Ожидаемый результат |
|---|---|
| `GET /analytics/summary` | доходы 5000.00, расходы 1000.00, баланс 4000.00 |
| `GET /analytics/by-category?type=expense` | `Food`: 1000.00, 100% |
| `GET /analytics/by-period?group_by=month` | одна запись за ноябрь 2026 |
| `GET /analytics/chart?type=expense` | метки `["Food"]`, значения `[1000.00]` |
| `GET /analytics/summary?date_from=2026-12-01` | все суммы 0, баланс 0 |
| `GET /analytics/by-period?group_by=year` | 422 |

### E2E-6. Группы

Нужны два пользователя: `owner` и `member`, а также третий, `outsider`.

| Шаг | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `owner`: `POST /groups` `Family` | 201, владелец уже в списке участников |
| 2 | `owner`: `POST /groups/{id}/members` с `member` | 201, в группе 2 участника |
| 3 | Повторное добавление `member` | 409 |
| 4 | `owner`: транзакция с `group_id` | 201 |
| 5 | `member`: `GET` этой транзакции | 200 |
| 6 | `member`: `PATCH` и `DELETE` этой транзакции | 403 |
| 7 | `outsider`: `GET` транзакции и `GET /groups/{id}` | 404 |
| 8 | `outsider`: создать транзакцию с `group_id` | 403 |
| 9 | `member`: `GET /groups/{id}/analytics/summary` | 200, суммы по транзакциям группы |
| 10 | `outsider`: `GET /groups/{id}/analytics/summary` | 404 |
| 11 | `member`: `DELETE /groups/{id}` | 403 |
| 12 | `owner`: удалить себя из участников | 400 |
| 13 | `owner`: `DELETE /groups/{id}` | 204; транзакция остаётся у автора с `group_id = null` |

### E2E-7. Регулярные платежи и напоминания

| Шаг | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `POST /recurring-payments`: `Internet`, expense, `700.00`, `monthly`, `next_due_date` = завтра, `remind_days_before = 1` | 201 |
| 2 | Платёж с датой в прошлом, с `amount = 0`, с `remind_days_before = 31` | 422 |
| 3 | `docker compose exec redis redis-cli ZRANGE reminders:schedule 0 -1 WITHSCORES` | в списке id платежа |
| 4 | Подождать до 30 секунд, `GET /notifications` | запись `payment.reminder` с названием и суммой |
| 5 | `GET /recurring-payments/upcoming?days=7` | платёж в списке |
| 6 | `POST /recurring-payments/{id}/pay` | 200, дата сдвинулась на месяц, создана транзакция |
| 7 | `GET /transactions` | появилась транзакция `Internet` |
| 8 | `PATCH` `is_active = false`, затем `/pay` | 200, затем 400; таймер удалён из Redis |
| 9 | `DELETE /notifications` | 204, список пуст |

Проверка WebSocket: подключитесь клиентом к
`ws://localhost:8000/api/v1/ws/notifications?token=<access_token>` и создайте транзакцию.
Событие `transaction.created` приходит сразу. С неверным токеном соединение закрывается.

### E2E-8. Экспорт

| Шаг | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `GET /export/transactions?format=csv` | файл `.csv`, заголовок и строки в порядке убывания даты, Excel открывает кириллицу |
| 2 | `GET /export/transactions?format=xlsx` | файл `.xlsx`, лист `Transactions`, суммы числами |
| 3 | `?type=income` | только доходы |
| 4 | Транзакция с названием `=SUM(A1)` | в файле значение начинается с `'` |
| 5 | `?format=pdf` | 422 |
| 6 | `?date_from=2026-12-02&date_to=2026-12-01` | 400 |
| 7 | `?group_id={чужая группа}` | 404 |

### E2E-9. Изоляция пользователей

| Шаг | Действие | Ожидаемый результат |
|---|---|---|
| 1 | Пользователь B запрашивает категорию, транзакцию, платёж пользователя A по id | 404 |
| 2 | B пытается изменить или удалить их | 404 |
| 3 | `GET /transactions`, `GET /analytics/summary` у B | пусто / нули |
| 4 | Любой защищённый эндпоинт без токена или с `Bearer garbage` | 401 |

### E2E-10. Развёртывание с нуля

| Шаг | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `docker compose down -v`, затем `docker compose up --build` | все контейнеры `Up`, у `api`, `db` и `redis` статус `healthy` |
| 2 | Логи `api` | `Running upgrade ... -> 0002_remind_days`, `Uvicorn running` |
| 3 | Логи `worker` | `Scheduled N active payments` |
| 4 | `GET /health` | `{"status": "ok"}` |
| 5 | `docker compose exec api pytest --cov=app/api --cov-fail-under=90 -q` | все тесты пройдены, покрытие `app/api` — 92%, порог 90% пройден |

## Известные ограничения

- События транзакций по WebSocket получает только автор, участники группы их не получают.
- Напоминания считаются по UTC-полуночи, без учёта часового пояса пользователя.
- Платёж, назначенный на 31-е число, после перехода в короткий месяц остаётся на последнем числе этого месяца.
- Токен WebSocket передаётся в параметре URL, для продакшена его лучше передавать в первом сообщении.
- Тесты строят схему БД из моделей, а миграции проверяются при старте контейнера `api`.
- Страница аналитики и графики на фронтенде не реализована: бэкенд отдаёт данные для диаграмм в JSON.
