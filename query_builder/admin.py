"""Admin registrations for query builder domain models."""

# Импорт admin для регистрации моделей в Django admin.
from django.contrib import admin

# Импорт моделей query_builder для управления шаблонами и исполнениями.
from query_builder.models import QueryExecution, QueryImportMapping, QueryTemplate


@admin.register(QueryTemplate)
class QueryTemplateAdmin(admin.ModelAdmin):
    """Админ-конфигурация избранных шаблонов запросов."""

    list_display = ("name", "endpoint", "is_favorite", "updated_at")
    list_filter = ("is_favorite", "endpoint", "created_at")
    search_fields = ("name", "description", "endpoint__path")
    readonly_fields = ("created_at", "updated_at", "preview_url")


@admin.register(QueryExecution)
class QueryExecutionAdmin(admin.ModelAdmin):
    """Админ-конфигурация фактов выполнения запросов."""

    list_display = (
        "id",
        "created_at",
        "execution_type",
        "endpoint",
        "response_status",
        "is_success",
        "response_time_ms",
    )
    list_filter = ("execution_type", "is_success", "response_status", "created_at")
    search_fields = ("final_url", "request_path", "error_message")
    readonly_fields = (
        "created_at",
        "updated_at",
        "endpoint",
        "execution_type",
        "query_template",
        "scheduled_query",
        "request_method",
        "request_path",
        "final_url",
        "path_params",
        "query_params",
        "response_status",
        "response_time_ms",
        "is_success",
        "error_message",
        "response_body",
        "response_headers",
    )


@admin.register(QueryImportMapping)
class QueryImportMappingAdmin(admin.ModelAdmin):
    """Админ-конфигурация правил импорта параметров из сохраненных данных."""

    list_display = ("name", "endpoint", "target_parameter_name", "source_dataset", "json_path")
    list_filter = ("endpoint", "created_at")
    search_fields = ("name", "target_parameter_name", "json_path", "source_dataset__name")
    readonly_fields = ("created_at", "updated_at")
