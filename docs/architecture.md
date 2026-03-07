# Архитектура проекта

## 1. Общая схема
Проект построен как монолит Django с доменными приложениями и четким разделением слоев:
- `opendota_api` — интеграция и metadata OpenDota API;
- `query_builder` — визуальный конструктор и запуск запросов;
- `saved_data` — сохранение и просмотр ответов;
- `scheduled_queries` — регулярные фоновые запросы;
- `core` — общие инфраструктурные элементы.

Рендеринг интерфейса: Django Templates.
Фоновые задачи: Celery Worker + Celery Beat.
Хранилища: PostgreSQL (основное), Redis (cache/broker/result backend).

## 2. Принципы слоёв
- `views`: только приём HTTP, вызов сервисов, выбор шаблона/редиректа.
- `forms`: пользовательская валидация входа.
- `services`: бизнес-правила, валидация metadata, external API orchestration.
- `models`: структура данных и инварианты домена.
- `tasks`: фоновое выполнение и orchestration расписаний.

## 3. Потоки данных
### 3.1 Ручной запрос
1. Пользователь выбирает endpoint и параметры в `query_builder`.
2. `QueryValidationService` валидирует значения по metadata.
3. `QueryExecutionService` вызывает `OpenDotaHttpClient`.
4. Клиент пишет `ApiUsageLog`, execution сервис пишет `QueryExecution`.
5. По желанию результат сохраняется в `SavedDataset`.

### 3.2 Автоматический запрос
1. Celery Beat запускает `dispatch_due_scheduled_queries`.
2. `SchedulerService.reserve_due_queries` резервирует due записи и двигает `next_run_at`.
3. Для каждой резервации запускается `run_scheduled_query`.
4. Выполнение идёт через общий `QueryExecutionService`.
5. Результат логируется в `ScheduledQueryExecutionLog` и при успехе сохраняется в `SavedDataset`.

### 3.3 Синхронизация metadata
1. Команда `sync_opendota_metadata` загружает OpenAPI JSON (`https://api.opendota.com/api`).
2. Сервис синхронизирует `ApiEndpointMetadata` и `ApiParameterMetadata`.
3. Применяются локальные бизнес-ограничения (`business_constraints.json`).
4. Результат фиксируется в `ApiMetadataSyncLog`.

## 4. Надежность
- Таймауты и retries на HTTP вызовах OpenDota API.
- Журналирование всех API обращений.
- Маскирование `api_key` в URL/логах.
- Защита от дублей auto-запусков через `select_for_update(skip_locked)` и уникальность `(scheduled_query, planned_for)`.

## 5. Расширяемость
- Новые endpoint-ы появляются после sync metadata без переписывания UI.
- Новые ограничения параметров добавляются в `opendota_api/metadata/business_constraints.json`.
- Query builder не зависит от hardcoded списков endpoint-ов.

## 6. Docker Runtime
- Локальный docker-стек использует отдельный one-shot сервис `init` для:
  - применения миграций;
  - `collectstatic`;
  - первичной синхронизации OpenDota metadata.
- Сервисы `web`, `worker`, `beat` запускаются после успешного завершения `init`.
- Флаг `SYNC_METADATA_ON_STARTUP` управляет выполнением sync в `init`.
