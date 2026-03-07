"""Admin registrations for OpenDota metadata and usage entities."""

# Импорт admin для регистрации моделей в Django admin.
from django.contrib import admin

# Импорт моделей приложения OpenDota для администрирования.
from opendota_api.models import (
    ApiEndpointMetadata,
    ApiMetadataSyncLog,
    ApiParameterConstraint,
    ApiParameterMetadata,
    ApiUsageLog,
)


@admin.register(ApiEndpointMetadata)
class ApiEndpointMetadataAdmin(admin.ModelAdmin):
    """Админ-конфигурация endpoint метаданных OpenDota."""

    # Колонки списка endpoint-ов в admin.
    list_display = ("method", "path", "operation_id", "is_active", "is_deprecated", "updated_at")
    # Фильтры для быстрого отбора endpoint-ов.
    list_filter = ("method", "is_active", "is_deprecated", "created_at")
    # Поля поиска endpoint-ов.
    search_fields = ("path", "operation_id", "summary", "description")
    # Поля только для чтения для сохранения аудита синхронизации.
    readonly_fields = ("created_at", "updated_at")


@admin.register(ApiParameterMetadata)
class ApiParameterMetadataAdmin(admin.ModelAdmin):
    """Админ-конфигурация параметров endpoint-ов OpenDota."""

    # Колонки списка параметров.
    list_display = (
        "name",
        "endpoint",
        "location",
        "data_type",
        "required",
        "allow_multiple",
        "position",
    )
    # Фильтры параметров по типу/расположению/обязательности.
    list_filter = ("location", "data_type", "required", "allow_multiple", "is_nullable")
    # Поля поиска параметров.
    search_fields = ("name", "slug", "description", "endpoint__path", "endpoint__operation_id")
    # Поля только для чтения.
    readonly_fields = ("created_at", "updated_at")


@admin.register(ApiParameterConstraint)
class ApiParameterConstraintAdmin(admin.ModelAdmin):
    """Админ-конфигурация бизнес-ограничений параметров."""

    # Отображаем ключевые колонки ограничения.
    list_display = ("endpoint", "source_parameter", "relation_type", "target_parameter", "updated_at")
    # Фильтрация по типу отношения.
    list_filter = ("relation_type", "created_at")
    # Поиск по endpoint и именам параметров.
    search_fields = (
        "endpoint__path",
        "source_parameter__name",
        "target_parameter__name",
        "message_ru",
    )
    # Только чтение для служебных timestamp.
    readonly_fields = ("created_at", "updated_at")


@admin.register(ApiMetadataSyncLog)
class ApiMetadataSyncLogAdmin(admin.ModelAdmin):
    """Админ-конфигурация журнала синхронизаций OpenAPI."""

    # Список полей журнала синхронизации.
    list_display = ("created_at", "status", "openapi_version", "endpoint_count", "parameter_count")
    # Фильтры по статусу и времени.
    list_filter = ("status", "created_at")
    # Поиск по версии и ошибке.
    search_fields = ("openapi_version", "error_message", "payload_checksum")
    # Все поля этой сущности должны быть readonly (журнал).
    readonly_fields = (
        "created_at",
        "updated_at",
        "source_url",
        "openapi_version",
        "endpoint_count",
        "parameter_count",
        "status",
        "error_message",
        "payload_checksum",
    )


@admin.register(ApiUsageLog)
class ApiUsageLogAdmin(admin.ModelAdmin):
    """Админ-конфигурация usage-логов API вызовов."""

    # Колонки usage лога в списке.
    list_display = (
        "created_at",
        "run_type",
        "http_method",
        "response_status",
        "success",
        "duration_ms",
        "used_api_key",
        "endpoint",
    )
    # Фильтры по типу запуска, успешности и статусам.
    list_filter = ("run_type", "success", "used_api_key", "response_status", "created_at")
    # Поиск по URL, ошибке и endpoint.
    search_fields = ("request_url", "error_message", "endpoint__path")
    # Поля, которые не должны редактироваться вручную.
    readonly_fields = (
        "created_at",
        "updated_at",
        "run_type",
        "endpoint",
        "request_url",
        "http_method",
        "query_params",
        "used_api_key",
        "response_status",
        "duration_ms",
        "success",
        "error_message",
        "rate_limit_remaining_minute",
        "rate_limit_remaining_day",
        "rate_limit_payload",
    )

