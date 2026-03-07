"""Project package initialization."""

# Импорт Celery приложения для корректного старта воркера через Django package import.
from .celery import app as celery_app

# Экспорт Celery приложения как часть публичного API пакета.
__all__ = ("celery_app",)

