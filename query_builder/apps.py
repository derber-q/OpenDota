"""Query builder app configuration."""

# Импорт AppConfig для конфигурации Django-приложения.
from django.apps import AppConfig


class QueryBuilderConfig(AppConfig):
    """Конфигурация приложения генератора запросов."""

    # Тип авто-поля PK по умолчанию.
    default_auto_field = "django.db.models.BigAutoField"
    # Техническое имя приложения.
    name = "query_builder"
    # Человекочитаемое имя приложения.
    verbose_name = "Query Builder"
