"""Core shared models."""

# Импорт models для объявления ORM-моделей Django.
from django.db import models


class TimeStampedModel(models.Model):
    """Абстрактная модель с датами создания и обновления записи."""

    # Время создания записи, заполняется автоматически при insert.
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    # Время последнего изменения записи, обновляется автоматически при save.
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        """Служебные мета-настройки абстрактной модели."""

        # Флаг абстрактности: таблица в БД не создается.
        abstract = True

