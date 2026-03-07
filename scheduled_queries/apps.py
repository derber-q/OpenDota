"""Scheduled queries app configuration."""

# Импорт AppConfig для объявления Django-приложения расписаний.
from django.apps import AppConfig


class ScheduledQueriesConfig(AppConfig):
    """Конфигурация приложения регулярных запросов."""

    # Тип авто-поля PK для моделей приложения.
    default_auto_field = "django.db.models.BigAutoField"
    # Техническое имя приложения.
    name = "scheduled_queries"
    # Человекочитаемое имя приложения.
    verbose_name = "Scheduled Queries"
