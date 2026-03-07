"""Core app configuration."""

# Импорт AppConfig для объявления конфигурации приложения Django.
from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Конфигурация служебного приложения core."""

    # Идентификатор типа авто-поля по умолчанию.
    default_auto_field = "django.db.models.BigAutoField"
    # Техническое имя приложения.
    name = "core"
    # Человекочитаемое имя для админ-панели.
    verbose_name = "Core"

