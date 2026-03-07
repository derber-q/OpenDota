# Доменная модель

## 1. Metadata слой OpenDota
### `ApiEndpointMetadata`
Хранит endpoint из OpenAPI:
- метод, путь, operation_id;
- описание, теги;
- response schema;
- raw operation JSON.

### `ApiParameterMetadata`
Хранит параметры endpoint-а:
- location (`path/query/...`), тип, enum, required;
- allow_multiple, item_type;
- raw schema.

### `ApiParameterConstraint`
Дополнительные бизнес-правила между параметрами:
- `conflicts` и `requires`;
- source/target параметры;
- optional source_values.

### `ApiMetadataSyncLog`
Журнал синхронизаций metadata.

### `ApiUsageLog`
Журнал реальных API обращений:
- run_type, endpoint, URL, статус, длительность;
- признаки лимитов из заголовков.

## 2. Query Builder
### `QueryTemplate`
Избранный шаблон запроса:
- endpoint;
- path/query параметры;
- preview URL;
- пользовательское имя и описание.

### `QueryExecution`
Факт выполнения запроса:
- ручной/автоматический запуск;
- endpoint, path/query параметры;
- итоговый URL;
- status/time/error;
- raw response JSON.

### `QueryImportMapping`
Сохранённое правило импорта значений из dataset в параметр.

## 3. Saved Data
### `SavedDataset`
Сохраненный результат выполнения:
- имя/описание;
- тип запуска (manual/automatic);
- query text;
- raw payload JSON;
- связь с `QueryExecution`.

## 4. Scheduled Queries
### `ScheduledQuery`
Периодический запрос:
- источник (`template` или `manual URL`);
- schedule (`interval` или `cron`);
- next/last run;
- активность и последняя ошибка.

### `ScheduledQueryExecutionLog`
Журнал запусков расписаний:
- planned_for (идемпотентный ключ);
- started/finished;
- status;
- ссылка на `QueryExecution`.

## 5. Ключевые связи
- `ApiEndpointMetadata 1 -> N ApiParameterMetadata`
- `ApiEndpointMetadata 1 -> N QueryTemplate`
- `QueryTemplate 1 -> N QueryExecution`
- `ScheduledQuery 1 -> N ScheduledQueryExecutionLog`
- `QueryExecution 1 -> N SavedDataset` (обычно 1:1 фактически)
- `SavedDataset 1 -> N QueryImportMapping`
