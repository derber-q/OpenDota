"""Service for synchronizing OpenDota metadata from official OpenAPI schema."""

# Импорт hashlib для вычисления checksum схемы и контроля изменений.
import hashlib
# Импорт json для загрузки локальных бизнес-ограничений.
import json
# Импорт logging для диагностических сообщений синхронизации.
import logging
# Импорт pathlib для безопасной работы с файлами метаданных.
from pathlib import Path
# Импорт typing для явных типов входных структур OpenAPI.
from typing import Any

# Импорт settings для чтения URL OpenAPI и таймаутов.
from django.conf import settings
# Импорт transaction для атомарного обновления метаданных.
from django.db import transaction
# Импорт slugify для стабильных slug имен параметров.
from django.utils.text import slugify
# Импорт requests для загрузки OpenAPI JSON.
import requests
# Импорт retry/decorators для устойчивого повторения временных сетевых ошибок.
from tenacity import retry, stop_after_attempt, wait_fixed

# Импорт моделей метаданных и журнала синхронизации.
from opendota_api.models import (
    ApiEndpointMetadata,
    ApiMetadataSyncLog,
    ApiParameterConstraint,
    ApiParameterMetadata,
)

# Инициализация логгера модуля синхронизации.
logger = logging.getLogger(__name__)


class OpenApiSyncService:
    """Сервис синхронизации endpoint/parameters из официальной схемы OpenDota."""

    # Список поддерживаемых HTTP методов для импорта из `paths`.
    SUPPORTED_METHODS = {"get", "post", "put", "patch", "delete"}

    def __init__(self):
        """Инициализирует параметры синхронизации и путь к локальным ограничениям."""

        # Инициализация URL OpenAPI источника из настроек проекта.
        self.source_url = settings.OPENDOTA_API_BASE_URL
        # Инициализация таймаута HTTP запроса схемы.
        self.timeout_seconds = settings.OPENDOTA_HTTP_TIMEOUT
        # Инициализация пути к файлу ручных бизнес-ограничений.
        self.constraints_path = Path(__file__).resolve().parent.parent / "metadata" / "business_constraints.json"

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(1))
    def _download_schema(self) -> dict[str, Any]:
        """Скачивает OpenAPI схему OpenDota и возвращает её как dict.

        Returns:
            dict[str, Any]: Полная OpenAPI схема.

        Raises:
            requests.RequestException: При сетевой или HTTP ошибке.
        """

        # Выполнение GET запроса на официальный endpoint со схемой OpenAPI.
        response = requests.get(
            self.source_url,
            timeout=self.timeout_seconds,
            headers={"User-Agent": "OpenDotaManager/1.0"},
        )
        # Проверка HTTP-статуса и генерация исключения при ошибке.
        response.raise_for_status()
        # Возврат JSON-объекта схемы.
        return response.json()

    def sync(self) -> ApiMetadataSyncLog:
        """Выполняет полную синхронизацию endpoint-ов и параметров из OpenAPI.

        Returns:
            ApiMetadataSyncLog: Запись журнала о результате синхронизации.
        """

        # Инициализация default значений журнала на случай ошибки до основной транзакции.
        log_status = ApiMetadataSyncLog.STATUS_SUCCESS
        error_message = ""
        openapi_version = ""
        endpoint_count = 0
        parameter_count = 0
        payload_checksum = ""

        try:
            # Загрузка удаленной OpenAPI схемы OpenDota.
            schema = self._download_schema()
            # Вычисление версии API из `info.version`.
            openapi_version = str(schema.get("info", {}).get("version", ""))
            # Вычисление checksum для контроля изменений схемы.
            payload_checksum = hashlib.sha256(
                json.dumps(schema, sort_keys=True).encode("utf-8")
            ).hexdigest()

            # Синхронизация в транзакции для целостности моделей endpoint/parameter/constraints.
            with transaction.atomic():
                # Обновление endpoint-ов и параметров по OpenAPI схеме.
                endpoint_count, parameter_count = self._sync_endpoints_and_parameters(schema)
                # Применение ручных бизнес-ограничений (конфликты/зависимости).
                self._sync_business_constraints()

        except Exception as exc:  # pylint: disable=broad-exception-caught
            # Перевод журнала в ошибочное состояние.
            log_status = ApiMetadataSyncLog.STATUS_FAILED
            # Сохранение текста исключения для диагностики в admin.
            error_message = str(exc)
            # Логирование исключения с stacktrace.
            logger.exception("OpenAPI sync failed")

        # Создание записи журнала синхронизации в любом случае.
        sync_log = ApiMetadataSyncLog.objects.create(
            source_url=self.source_url,
            openapi_version=openapi_version,
            endpoint_count=endpoint_count,
            parameter_count=parameter_count,
            status=log_status,
            error_message=error_message,
            payload_checksum=payload_checksum,
        )
        return sync_log

    def _sync_endpoints_and_parameters(self, schema: dict[str, Any]) -> tuple[int, int]:
        """Синхронизирует endpoint и parameter метаданные из OpenAPI JSON.

        Args:
            schema: Полная OpenAPI схема.

        Returns:
            tuple[int, int]: Количество активных endpoint-ов и параметров.
        """

        # Инициализация словаря components.schemas для разрешения `$ref` ссылок.
        components = schema.get("components", {})
        # Инициализация полного списка paths из OpenAPI.
        paths = schema.get("paths", {})

        # Инициализация набора operation_id для контроля деактивации удаленных endpoint-ов.
        active_operation_ids: set[str] = set()

        # Итерация по всем путям и HTTP методам OpenAPI.
        for path, path_item in paths.items():
            # Инициализация списка общих path-level параметров.
            path_level_parameters = path_item.get("parameters", [])
            for raw_method, operation in path_item.items():
                # Пропуск элементов path-item, которые не являются HTTP-методами.
                if raw_method not in self.SUPPORTED_METHODS:
                    continue

                # Инициализация operation_id с fallback на стабильный slug при отсутствии в схеме.
                operation_id = operation.get("operationId") or slugify(f"{raw_method}_{path}").replace("-", "_")
                active_operation_ids.add(operation_id)

                # Инициализация endpoint-описательных полей.
                summary = operation.get("summary", "")
                description = operation.get("description", "")
                description_ru = summary or description
                tags = operation.get("tags", [])
                is_deprecated = bool(operation.get("deprecated", False))
                response_schema = self._extract_primary_response_schema(operation=operation, schema=schema)

                # Создание или обновление endpoint записи.
                endpoint, _created = ApiEndpointMetadata.objects.update_or_create(
                    operation_id=operation_id,
                    defaults={
                        "method": raw_method.upper(),
                        "path": path,
                        "summary": summary,
                        "description": description,
                        "description_ru": description_ru,
                        "tags": tags,
                        "response_schema": response_schema,
                        "raw_operation": operation,
                        "is_active": True,
                        "is_deprecated": is_deprecated,
                    },
                )

                # Синхронизация параметров текущего endpoint-а.
                self._sync_parameters_for_endpoint(
                    endpoint=endpoint,
                    path_level_parameters=path_level_parameters,
                    operation_parameters=operation.get("parameters", []),
                    components=components,
                )

        # Деактивация endpoint-ов, которых больше нет в свежей схеме.
        ApiEndpointMetadata.objects.exclude(operation_id__in=active_operation_ids).update(is_active=False)

        # Подсчет активных endpoint-ов и общего количества параметров.
        endpoint_count = ApiEndpointMetadata.objects.filter(is_active=True).count()
        parameter_count = ApiParameterMetadata.objects.filter(endpoint__is_active=True).count()
        return endpoint_count, parameter_count

    def _sync_parameters_for_endpoint(
        self,
        *,
        endpoint: ApiEndpointMetadata,
        path_level_parameters: list[dict[str, Any]],
        operation_parameters: list[dict[str, Any]],
        components: dict[str, Any],
    ) -> None:
        """Синхронизирует список параметров конкретного endpoint-а.

        Args:
            endpoint: Endpoint metadata объект.
            path_level_parameters: Параметры на уровне path-item.
            operation_parameters: Параметры уровня operation.
            components: Блок components OpenAPI для resolve `$ref`.

        Returns:
            None: Метод обновляет записи параметров в БД.
        """

        # Объединение path-level и operation-level параметров с приоритетом operation-level.
        combined_parameters = [*path_level_parameters, *operation_parameters]
        deduplicated_parameters: dict[tuple[str, str], dict[str, Any]] = {}
        for parameter in combined_parameters:
            resolved_parameter = self._resolve_reference(parameter, components=components)
            param_name = resolved_parameter.get("name", "")
            location = resolved_parameter.get("in", ApiParameterMetadata.LOCATION_QUERY)
            if not param_name:
                continue
            deduplicated_parameters[(param_name, location)] = resolved_parameter
        merged_parameters = list(deduplicated_parameters.values())
        # Инициализация списка id активных параметров для последующей очистки устаревших.
        active_param_ids: list[int] = []

        # Проход по всем параметрам endpoint-а в стабильном порядке.
        for position, parameter in enumerate(merged_parameters):
            # Параметр уже разрешен и дедуплицирован на этапе объединения.
            resolved_parameter = parameter
            # Инициализация имени параметра.
            param_name = resolved_parameter.get("name", "")
            # Инициализация местоположения параметра (path/query/...).
            location = resolved_parameter.get("in", ApiParameterMetadata.LOCATION_QUERY)

            # Пропуск некорректно описанных параметров без имени.
            if not param_name:
                continue

            # Извлечение raw schema параметра.
            schema = resolved_parameter.get("schema", {})
            # Разрешение `$ref` внутри schema при наличии.
            resolved_schema = self._resolve_reference(schema, components=components)

            # Инициализация базового типа данных параметра.
            data_type = resolved_schema.get("type", ApiParameterMetadata.TYPE_STRING)
            # Инициализация типа элементов массива при data_type=array.
            item_type = self._extract_array_item_type(resolved_schema, components=components)
            # Инициализация признака множественности значений.
            allow_multiple = data_type == ApiParameterMetadata.TYPE_ARRAY
            # Инициализация enum значений параметра.
            enum_values = resolved_schema.get("enum", [])
            # Инициализация default значения параметра.
            default_value = resolved_schema.get("default")
            # Инициализация example значения параметра.
            example_value = resolved_parameter.get("example", resolved_schema.get("example"))
            # Инициализация nullable признака параметра.
            is_nullable = bool(resolved_schema.get("nullable", False))
            # Инициализация required признака (path параметры обязательны по OpenAPI).
            required = bool(resolved_parameter.get("required", False)) or location == ApiParameterMetadata.LOCATION_PATH

            # Создание или обновление записи параметра.
            parameter, _created = ApiParameterMetadata.objects.update_or_create(
                endpoint=endpoint,
                name=param_name,
                location=location,
                defaults={
                    "slug": slugify(param_name).replace("-", "_"),
                    "description": resolved_parameter.get("description", ""),
                    "description_ru": resolved_parameter.get("description", ""),
                    "required": required,
                    "data_type": self._normalize_data_type(data_type),
                    "item_type": item_type,
                    "data_format": resolved_schema.get("format", ""),
                    "enum_values": enum_values,
                    "default_value": default_value,
                    "example_value": example_value,
                    "allow_multiple": allow_multiple,
                    "is_nullable": is_nullable,
                    "schema_raw": resolved_schema,
                    "position": position,
                },
            )
            # Сохранение id параметра в список активных.
            active_param_ids.append(parameter.id)

        # Очистка параметров endpoint-а, отсутствующих в новой версии схемы.
        stale_params = endpoint.parameters.exclude(id__in=active_param_ids)
        stale_params.delete()

    def _extract_primary_response_schema(self, *, operation: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
        """Извлекает схему основного успешного ответа endpoint-а.

        Args:
            operation: OpenAPI operation объект.
            schema: Полная OpenAPI схема (для resolve `$ref`).

        Returns:
            dict[str, Any]: JSON schema ответа или пустой dict.
        """

        # Инициализация блока responses текущей operation.
        responses = operation.get("responses", {})
        # Инициализация приоритетных кодов успешного ответа.
        preferred_codes = ["200", "201", "202", "default"]

        # Поиск первого доступного ответа из приоритетного набора кодов.
        for code in preferred_codes:
            # Получение описания response для выбранного кода.
            response_definition = responses.get(code)
            if not response_definition:
                continue
            # Доступ к application/json контенту response.
            content = response_definition.get("content", {})
            json_content = content.get("application/json", {})
            raw_schema = json_content.get("schema", {})
            # Возврат resolved схемы успешного ответа.
            return self._resolve_reference(raw_schema, components=schema.get("components", {}))

        # Возврат пустой схемы, если успешный response не описан.
        return {}

    def _resolve_reference(self, payload: dict[str, Any], *, components: dict[str, Any]) -> dict[str, Any]:
        """Разрешает OpenAPI `$ref` в локальный объект schema/parameter.

        Args:
            payload: Исходный schema/parameter объект.
            components: OpenAPI components для резолва ссылок.

        Returns:
            dict[str, Any]: Разрешенный объект или исходный payload.
        """

        # Возврат исходного payload, если он не словарь.
        if not isinstance(payload, dict):
            return payload

        # Извлечение ref ссылки, если она присутствует.
        ref = payload.get("$ref")
        if not ref:
            return payload

        # Пропуск внешних/неподдерживаемых ref ссылок.
        if not ref.startswith("#/components/"):
            return payload

        # Разбиение пути ref на сегменты для последовательного обхода dict.
        segments = ref.lstrip("#/").split("/")
        # Инициализация указателя на корневой объект компонента.
        current: Any = {"components": components}
        for segment in segments:
            # Безопасный проход по сегментам ref пути.
            if not isinstance(current, dict) or segment not in current:
                return payload
            current = current[segment]

        # Возврат копии resolved объекта и merge с исходным payload (кроме $ref).
        resolved = dict(current) if isinstance(current, dict) else payload
        merged = {**resolved, **{k: v for k, v in payload.items() if k != "$ref"}}
        return merged

    def _extract_array_item_type(self, schema: dict[str, Any], *, components: dict[str, Any]) -> str:
        """Извлекает тип элементов для параметров типа `array`.

        Args:
            schema: Схема параметра.
            components: OpenAPI components.

        Returns:
            str: Тип элемента массива или пустая строка.
        """

        # Возврат пустой строки для не-array параметров.
        if schema.get("type") != "array":
            return ""

        # Извлечение схемы `items` массива.
        raw_items = schema.get("items", {})
        # Разрешение `$ref` внутри items.
        resolved_items = self._resolve_reference(raw_items, components=components)
        # Возврат типа элементов массива.
        return resolved_items.get("type", "string")

    def _normalize_data_type(self, raw_type: str) -> str:
        """Нормализует тип данных параметра к списку допустимых типовых значений.

        Args:
            raw_type: Сырой тип из OpenAPI schema.

        Returns:
            str: Допустимый тип из ApiParameterMetadata.TYPE_CHOICES.
        """

        # Инициализация множества поддерживаемых типов.
        supported_types = {
            ApiParameterMetadata.TYPE_STRING,
            ApiParameterMetadata.TYPE_INTEGER,
            ApiParameterMetadata.TYPE_NUMBER,
            ApiParameterMetadata.TYPE_BOOLEAN,
            ApiParameterMetadata.TYPE_ARRAY,
            ApiParameterMetadata.TYPE_OBJECT,
        }
        # Возврат сырого типа, если он поддерживается моделью.
        if raw_type in supported_types:
            return raw_type
        # Fallback на string для неизвестных типов.
        return ApiParameterMetadata.TYPE_STRING

    def _sync_business_constraints(self) -> None:
        """Синхронизирует ручные бизнес-ограничения параметров из локального JSON файла.

        Returns:
            None: Метод обновляет таблицу ApiParameterConstraint.
        """

        # Полная очистка старых бизнес-ограничений перед обновлением.
        ApiParameterConstraint.objects.all().delete()

        # Пропуск, если файл ограничений отсутствует.
        if not self.constraints_path.exists():
            return

        # Загрузка JSON-файла с ограничениями.
        constraints_payload = json.loads(self.constraints_path.read_text(encoding="utf-8"))
        # Инициализация списка правил ограничений.
        constraints = constraints_payload.get("constraints", [])

        # Последовательное создание правил ограничений.
        for rule in constraints:
            # Инициализация operation_id endpoint-а для правила.
            operation_id = rule.get("operation_id", "")
            # Инициализация имени source параметра.
            source_name = rule.get("source_parameter", "")
            # Инициализация имени target параметра.
            target_name = rule.get("target_parameter", "")
            # Инициализация типа отношения (conflicts/requires).
            relation_type = rule.get("relation_type", ApiParameterConstraint.RELATION_CONFLICTS)

            # Поиск endpoint-а по operation_id.
            endpoint = ApiEndpointMetadata.objects.filter(operation_id=operation_id, is_active=True).first()
            if endpoint is None:
                logger.warning("Constraint skipped, endpoint not found: %s", operation_id)
                continue

            # Поиск source/target параметров внутри endpoint-а.
            source_parameter = endpoint.parameters.filter(name=source_name).first()
            target_parameter = endpoint.parameters.filter(name=target_name).first()
            if source_parameter is None or target_parameter is None:
                logger.warning(
                    "Constraint skipped, params missing: %s (%s -> %s)",
                    operation_id,
                    source_name,
                    target_name,
                )
                continue

            # Создание записи ограничения.
            ApiParameterConstraint.objects.create(
                endpoint=endpoint,
                source_parameter=source_parameter,
                target_parameter=target_parameter,
                relation_type=relation_type,
                source_values=rule.get("source_values", []),
                message_ru=rule.get("message_ru", ""),
                metadata=rule.get("metadata", {}),
            )

