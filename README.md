# To-Do List (Менеджер задач)

Полноценное клиент-серверное веб-приложение для управления задачами, выполненное в рамках дисциплины «Разработка интернет-приложений» (РИП).

## Стек технологий

- **Backend:** Python 3.11+ / FastAPI, SQLAlchemy (ORM), PyJWT, bcrypt, WebSockets, Uvicorn.
- **Frontend:** React 19 (Vite SPA), чистый CSS без тяжелых UI-фреймворков.
- **База данных:** PostgreSQL 16 (в Docker Compose) / SQLite (для быстрого локального запуска).
- **Инфраструктура:** Docker, Docker Compose, Nginx (раздача статики и reverse-proxy).

---

## Реализованные пункты ТЗ

1. **Backend API (JSON CRUD):**
   - Полный REST API со строгими JSON-ответами на FastAPI.
   - CRUD-операции для задач: создание, получение списка с фильтрами, редактирование, удаление, очистка выполненных задач.
   - Автоматическая интерактивная документация Swagger UI доступна по адресу `http://localhost:8000/docs`.

2. **Frontend SPA на React:**
   - Одностраничное приложение на React + Vite.
   - Форма добавления задачи с выбором приоритета (`low`, `medium`, `high`) и дедлайна.
   - Список задач с отметкой выполнения (чекбокс), редактированием в модальном окне и удалением.
   - Фильтрация по статусу (Все, Активные, Выполненные), приоритету и текстовый поиск.

3. **Интеграция Frontend и Backend:**
   - Взаимодействие через `fetch` с централизованным модулем `api.js`.
   - Настроен CORS на стороне FastAPI (`CORSMiddleware`).
   - Мгновенное сохранение всех действий в базе данных.

4. **Консольная команда (CLI):**
   - Скрипт `cli.py` на базе `argparse`.
   - Команды:
     - `python cli.py seed` — первичное наполнение БД тестовыми задачами.
     - `python cli.py list` — вывод текущих задач в виде форматированной ASCII-таблицы.
     - `python cli.py add "Название" --priority high` — добавление задачи из консоли.
     - `python cli.py clear-completed` — удаление всех выполненных задач.
   - Поддерживает как работу через запущенный API-сервер (с мгновенным уведомлением клиентов по WebSockets), так и автономный режим прямой записи в БД.

5. **WebSockets на Backend:**
   - Эндпоинт `/ws` на базе встроенных WebSockets в FastAPI.
   - Менеджер соединений (`ConnectionManager`), рассылающий события `task_created`, `task_updated`, `task_deleted`, `tasks_cleared`, `tasks_seeded` всем активным клиентам.
   - События отправляются как при изменениях через веб-интерфейс, так и при вызове команд CLI.

6. **WebSockets на Frontend:**
   - Кастомный хук `useTaskWebSocket` с авто-реконнектом.
   - Автоматическое обновление списка задач в реальном времени на всех открытых вкладках без перезагрузки страницы.
   - Индикатор состояния сокета (🟢 Онлайн / 🔴 Переподключение) в шапке приложения.

7. **Авторизация по токену (JWT Bearer):**
   - Регистрация (`/api/auth/register`) и вход (`/api/auth/login`).
   - Хеширование паролей через `bcrypt`.
   - Выдача JWT токена и защита CRUD-эндпоинтов через заголовок `Authorization: Bearer <token>`.
   - Формы входа и регистрации на фронтенде с сохранением токена в `localStorage`.

8. **Docker и Docker Compose:**
   - Multi-stage `Dockerfile` для фронтенда (сборка Vite + Nginx).
   - `Dockerfile` для бэкенда на базе `python:3.11-slim`.
   - Файл `docker-compose.yml`, разворачивающий базу данных PostgreSQL, FastAPI и Nginx одной командой.

---

## Структура проекта

```text
РИП Малахов/
├── docker-compose.yml       # Спецификация запуска сервисов (db, backend, frontend)
├── cli.py                   # Консольная утилита управления задачами (CLI)
├── README.md                # Документация проекта
├── .env.example             # Пример конфигурации переменных окружения
├── backend/
│   ├── Dockerfile           # Образ FastAPI бэкенда
│   ├── requirements.txt     # Python-зависимости
│   └── app/
│       ├── __init__.py
│       ├── main.py          # Инициализация FastAPI, CORS и маршрутов
│       ├── config.py        # Настройки, секреты и CORS-источники
│       ├── database.py      # Подключение к БД и сессии SQLAlchemy
│       ├── models.py        # SQLAlchemy-модели User и Task
│       ├── schemas.py       # Pydantic-схемы валидации данных
│       ├── auth.py          # Хеширование паролей, JWT и зависимости
│       ├── websocket.py     # ConnectionManager для WebSocket
│       └── routers/
│           ├── auth.py      # Роутер авторизации (/api/auth)
│           ├── tasks.py     # Роутер задач (/api/tasks)
│           └── cli_api.py   # Эндпоинты для CLI с триггером WebSockets
└── frontend/
    ├── Dockerfile           # Multi-stage сборка фронтенда
    ├── nginx.conf           # Конфигурация Nginx (SPA + проксирование API/WS)
    ├── package.json
    ├── vite.config.js       # Конфигурация Vite с dev-proxy
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx          # Главный компонент и логика приложения
        ├── App.css          # Стили оформления
        ├── index.css        # Базовый сброс стилей
        ├── api.js           # Клиент API с Bearer-токеном
        ├── useWebSocket.js  # Хук реального времени WebSockets
        └── components/
            ├── Navbar.jsx        # Шапка с индикатором WS и профилем
            ├── AuthForm.jsx      # Формы входа и регистрации
            ├── TaskForm.jsx      # Форма создания задачи
            ├── TaskList.jsx      # Список задач
            ├── TaskItem.jsx      # Карточка отдельной задачи
            ├── TaskEditModal.jsx # Модальное окно редактирования
            └── FilterBar.jsx     # Фильтры, поиск и удаление завершенных
```

---

## Быстрый запуск через Docker Compose

Для запуска всей инфраструктуры (Frontend + Backend + PostgreSQL) достаточно выполнить в корне проекта:

```bash
docker compose up --build
```

После завершения сборки будут доступны:
- **Веб-приложение (Frontend):** [http://localhost:3000](http://localhost:3000)
- **Backend API:** [http://localhost:8000](http://localhost:8000)
- **Документация Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)

Остановка контейнеров:
```bash
docker compose down
```

---

## Локальный запуск без Docker (для разработки)

### 1. Запуск Backend

```bash
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
*По умолчанию локально используется SQLite-файл `todo.db`.*

### 2. Запуск Frontend

В отдельном терминале:
```bash
cd frontend
npm install
npm run dev
```
Фронтенд запустится на [http://localhost:5173](http://localhost:5173).

---

## Использование консольной команды (CLI)

Консольная команда позволяет управлять базой данных прямо из терминала. Если запущен backend-сервер, команда отправляет запрос через API и сервер **мгновенно обновляет все открытые вкладки браузера через WebSocket**.

```bash
# 1. Заполнение базы данных тестовыми задачами студента
python cli.py seed

# 2. Вывод списка текущих задач в виде таблицы
python cli.py list

# 3. Добавление новой задачи через терминал
python cli.py add "Подготовиться к защите РИП" --desc "Повторить архитектуру клиент-сервер" --priority high

# 4. Очистка всех выполненных задач
python cli.py clear-completed
```

*Тестовый пользователь по умолчанию:* логин `student`, пароль `password123`.
