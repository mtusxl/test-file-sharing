# File Download and Analysis Service

Сервис для скачивания файлов из внешнего API, управления файлами и статистического анализа содержимого.

## 📋 Описание

Сервис предоставляет:
- Асинхронное скачивание файлов из внешнего API с поддержкой rate limiting
- Хранение метаданных файлов в PostgreSQL
- Кэширование статуса загрузки в Redis
- Статистический анализ цифрового содержимого файлов
- Веб-интерфейс на Bootstrap 5
- RESTful API с полной Swagger документацией

## 🛠️ Технологический стек

### Backend
- **Python 3.12+**
- **FastAPI** - веб-фреймворк
- **SQLAlchemy 2.0 async** - ORM
- **PostgreSQL** - основная БД
- **Redis** - кэширование статуса
- **Alembic** - миграции
- **Pydantic v2** - валидация данных
- **httpx** - async HTTP клиент

### Frontend
- **Jinja2** - шаблонизатор
- **Bootstrap 5** - CSS фреймворк
- **Vanilla JavaScript** - интерактивность

### Инфраструктура
- **Docker** & **Docker Compose**
- **Poetry** - управление зависимостями
- **pytest** - тестирование

## 🚀 Быстрый старт

### Предварительные требования
- Docker и Docker Compose
- Poetry (для локальной разработки)

### Запуск через Docker

```bash
# 1. Клонировать репозиторий
git clone <repository-url>
cd file-sharing

# 2. Создать файл .env из примера
cp .env.example .env

# 3. Запустить контейнеры
docker compose up -d --build

# 4. Проверить работу
curl http://localhost:8000

Локальная разработка
bash

# 1. Установить зависимости
poetry install

# 2. Активировать окружение
poetry shell

# 3. Запустить PostgreSQL и Redis
docker compose up -d postgres redis

# 4. Запустить приложение
uvicorn app.main:app --reload

📖 Документация API

После запуска документация доступна по адресам:

    Swagger UI: http://localhost:8000/docs

    ReDoc: http://localhost:8000/redoc

Основные эндпоинты
Скачивание файлов
text

POST   /api/download/start     - Запустить скачивание
GET    /api/download/status     - Получить статус

Управление файлами
text

GET    /api/files/              - Список файлов (пагинация)
GET    /api/files/{id}          - Информация о файле
POST   /api/files/analyze       - Анализ выбранных файлов

Результаты анализа
text

GET    /api/calc/               - Список результатов
GET    /api/calc/{id}           - Результат по ID

🧪 Тестирование
Запуск тестов
bash

# Все тесты
docker compose exec app pytest -v

# С покрытием
docker compose exec app pytest -v --cov=app --cov-report=term-missing

# Конкретный файл
docker compose exec app pytest tests/test_api/test_files.py -v

Структура тестов
text

tests/
├── test_api/              # API тесты
│   ├── test_calc.py      # Тесты расчетов
│   ├── test_download.py  # Тесты скачивания
│   └── test_files.py     # Тесты файлов
├── test_services/         # Сервисные тесты
│   ├── test_analyzer.py  # Тесты анализатора
│   ├── test_downloader.py # Тесты скачивания
│   └── test_external_api.py # Тесты внешнего API
└── conftest.py           # Конфигурация тестов

📁 Структура проекта
text

app/
├── api/                   # API слой
│   └── routes/           # Эндпоинты
│       ├── calc.py       # Результаты анализов
│       ├── download.py   # Скачивание файлов
│       └── files.py      # Управление файлами
├── core/                 # Ядро приложения
│   ├── config.py         # Конфигурация
│   └── redis.py          # Redis клиент
├── db/                   # База данных
│   ├── models.py         # SQLAlchemy модели
│   ├── session.py        # Сессии БД
│   └── repositories/     # Репозитории
│       ├── calc_repository.py
│       └── file_repository.py
├── schemas/              # Pydantic схемы
│   ├── calc.py           # Схемы расчетов
│   └── file.py           # Схемы файлов
├── services/             # Бизнес-логика
│   ├── analyzer.py       # Анализ файлов
│   ├── downloader.py     # Скачивание
│   └── external_api.py   # Внешнее API
├── static/               # Статические файлы
│   ├── css/             # Стили
│   └── js/              # JavaScript
├── templates/            # HTML шаблоны
│   ├── base.html        # Базовый шаблон
│   ├── files.html       # Страница файлов
│   └── index.html       # Главная страница
└── main.py              # Точка входа

🔧 Конфигурация

Переменные окружения (.env):
env

# Database
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=test_task
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0

# External API
EXTERNAL_API_BASE_URL=http://mock-api:8001
CANDIDATE_ID=your-candidate-id

# Application
APP_NAME=File Downloader Service
DEBUG=true
SECRET_KEY=your-secret-key

# Download settings
MAX_FILES_PER_REQUEST=3
MAX_RETRIES=5
RETRY_AFTER_DEFAULT=60

🏗️ Архитектурные решения
Почему BackgroundTasks вместо Celery?

    Задача ограниченного масштаба (до 250 файлов)

    Нет необходимости в распределенной очереди

    Легковесное решение для коротких задач

    Простота реализации и поддержки

Почему такая структура?

    Чистое разделение ответственности:

        Routes → только HTTP обработка

        Services → бизнес-логика

        Repositories → работа с БД

    Асинхронность везде - максимальная производительность

    Dependency Injection - тестируемость и гибкость

Как масштабировать?

    Горизонтальное масштабирование: добавить несколько инстансов приложения за балансировщиком

    Очередь задач: заменить BackgroundTasks на Celery + Redis

    Кэширование: добавить Redis для результатов анализа

    Репликация БД: master-slave для PostgreSQL

🐛 Обработка ошибок

    429 Too Many Requests: ожидание Retry-After

    403 Forbidden: ожидание разблокировки

    Сетевые ошибки: exponential backoff

    Логирование: все ошибки логируются

📊 Покрытие тестами

Текущее покрытие: 58%

Покрыты:

    ✅ Все API эндпоинты

    ✅ Основная бизнес-логика

    ✅ Взаимодействие с внешним API

    ✅ Обработка ошибок

    ✅ Анализ файлов

🤝 Вклад в проект

    Форкнуть репозиторий

    Создать ветку для фичи (git checkout -b feature/amazing)

    Закоммитить изменения (git commit -m 'Add amazing feature')

    Запушить ветку (git push origin feature/amazing)

    Открыть Pull Request

📄 Лицензия

MIT
👨‍💻 Автор

[Ваше имя]

⭐️ Если этот проект помог вам, поставьте звезду на GitHub!
