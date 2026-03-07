"""Admin registrations for scheduled query entities."""

# Импорт admin для регистрации моделей расписаний в Django admin.
from django.contrib import admin

# Импорт моделей расписаний и журнала их запусков.
from scheduled_queries.models import ScheduledQuery, ScheduledQueryExecutionLog


@admin.register(ScheduledQuery)
class ScheduledQueryAdmin(admin.ModelAdmin):
    """Админ-конфигурация регулярных автоматических запросов."""

    list_display = (
        "name",
        "is_active",
        "schedule_type",
        "interval_value",
        "interval_unit",
        "next_run_at",
        "last_run_at",
    )
    list_filter = ("is_active", "schedule_type", "source_type", "interval_unit", "created_at")
    search_fields = ("name", "description", "manual_query_url")
    readonly_fields = (
        "created_at",
        "updated_at",
        "endpoint",
        "path_params",
        "query_params",
        "last_run_at",
        "next_run_at",
        "last_error",
    )


@admin.register(ScheduledQueryExecutionLog)
class ScheduledQueryExecutionLogAdmin(admin.ModelAdmin):
    """Админ-конфигурация журнала запусков регулярных запросов."""

    list_display = ("scheduled_query", "planned_for", "status", "started_at", "finished_at", "query_execution")
    list_filter = ("status", "planned_for", "created_at")
    search_fields = ("scheduled_query__name", "error_message")
    readonly_fields = (
        "created_at",
        "updated_at",
        "scheduled_query",
        "planned_for",
        "started_at",
        "finished_at",
        "status",
        "query_execution",
        "error_message",
    )
