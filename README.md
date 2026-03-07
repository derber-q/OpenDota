# OpenDota Manager

Django веб-приложение для metadata-driven работы с OpenDota API:
- визуальный генератор запросов;
- сохранение и просмотр результатов;
- регулярные автоматические запросы (Celery + Beat);
- мониторинг использования API и лимитов.

## Основные приложения
- `query_builder` — конструктор и выполнение запросов, избранные шаблоны.
- `saved_data` — база сохранённых ответов и универсальный data viewer.
- `scheduled_queries` — регулярные фоновые запросы и журналы запусков.
- `opendota_api` — metadata OpenAPI, sync-команда, HTTP клиент, usage dashboard.
- `core` — общие инфраструктурные компоненты.

## Технологии
- Python, Django Templates
- PostgreSQL (основная БД)
- Redis (cache/broker/backend)
- Celery + Celery Beat
- pytest + pytest-django + factory_boy

## Быстрый старт (Docker)
1. Скопируйте `.env.example` в `.env`.
2. Запустите:
   ```bash
   docker compose up --build -d
   ```
3. Дождитесь завершения `init`-сервиса:
   ```bash
   docker compose logs -f init
   ```
4. Приложение: `http://localhost:8000`
5. Админка: `http://localhost:8000/admin`

`init` сервис выполняет:
- `python manage.py migrate`
- `python manage.py collectstatic --noinput`
- `python manage.py sync_opendota_metadata` (если `SYNC_METADATA_ON_STARTUP=1`)

Основные контейнеры:
- `db` — PostgreSQL;
- `redis` — Redis;
- `web` — Django;
- `worker` — Celery Worker;
- `beat` — Celery Beat;
- `init` — one-shot инициализация БД/metadata.

Остановка:
```bash
docker compose down
```

## Локальный запуск без Docker
1. Установите PostgreSQL и Redis.
2. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
3. Создайте `.env` на основе `.env.example`.
4. Примените миграции:
   ```bash
   python manage.py migrate
   ```
5. Синхронизируйте metadata OpenDota:
   ```bash
   python manage.py sync_opendota_metadata
   ```
6. (Опционально) Создайте demo-данные:
   ```bash
   python manage.py seed_demo_data
   ```
7. Запустите Django:
   ```bash
   python manage.py runserver
   ```
8. Запустите Celery worker:
   ```bash
   celery -A opendota_manager worker -l info
   ```
9. Запустите Celery beat:
   ```bash
   celery -A opendota_manager beat -l info
   ```

## Команды
- Синхронизация metadata:
  ```bash
  python manage.py sync_opendota_metadata
  ```
- Demo seed:
  ```bash
  python manage.py seed_demo_data
  ```
- Тесты:
  ```bash
  pytest
  ```

## Документация сопровождения
- [AGENTS.md](AGENTS.md)
- [docs/architecture.md](docs/architecture.md)
- [docs/coding_rules.md](docs/coding_rules.md)
- [docs/domain_model.md](docs/domain_model.md)
- [docs/query_builder_metadata.md](docs/query_builder_metadata.md)
- [docs/assumptions.md](docs/assumptions.md)

## Важные замечания
- UI и сообщения пользователю — на русском.
- Кодовые идентификаторы — на английском.
- Любые будущие изменения обязаны сопровождаться обновлением тестов и документации.
