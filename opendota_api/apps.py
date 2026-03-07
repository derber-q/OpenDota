"""OpenDota API integration app configuration."""

# Импорт AppConfig для декларации конфигурации Django-приложения.
from django.apps import AppConfig


class OpendotaApiConfig(AppConfig):
    """Конфигурация приложения интеграции и метаданных OpenDota API."""

    # Тип auto field по умолчанию.
    default_auto_field = "django.db.models.BigAutoField"
    # Техническое имя приложения.
    name = "opendota_api"
    # Человекочитаемое имя приложения.
    verbose_name = "OpenDota API"

