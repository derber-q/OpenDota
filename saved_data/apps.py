"""Saved data app configuration."""

# Импорт AppConfig для объявления конфигурации Django-приложения.
from django.apps import AppConfig


class SavedDataConfig(AppConfig):
    """Конфигурация приложения просмотра сохраненных данных."""

    # Тип авто-поля PK по умолчанию.
    default_auto_field = "django.db.models.BigAutoField"
    # Техническое имя приложения.
    name = "saved_data"
    # Человекочитаемое имя приложения.
    verbose_name = "Saved Data"
