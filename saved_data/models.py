"""Models for storing and reading saved OpenDota query results."""

# Импорт models для описания ORM-структур хранимых данных.
from django.db import models

# Импорт TimeStampedModel для единых полей аудита.
from core.models import TimeStampedModel


class SavedDataset(TimeStampedModel):
    """Сохраненный результат выполнения запроса к OpenDota API."""

    SOURCE_MANUAL = "manual"
    SOURCE_AUTOMATIC = "automatic"

    SOURCE_CHOICES = [
        (SOURCE_MANUAL, "Ручной"),
        (SOURCE_AUTOMATIC, "Автоматический"),
    ]

    # Пользовательское имя набора данных.
    name = models.CharField("Название", max_length=255)
    # Дополнительное описание назначения набора данных.
    description = models.TextField("Описание", blank=True)
    # Ссылка на исполнение запроса, из которого был сохранен dataset.
    execution = models.ForeignKey(
        "query_builder.QueryExecution",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="saved_datasets",
        verbose_name="Исполнение запроса",
    )
    # Тип запуска сохраненных данных (ручной/автоматический).
    source_type = models.CharField("Тип запуска", max_length=16, choices=SOURCE_CHOICES)
    # Текст итогового запроса (URL), по которому получены данные.
    query_text = models.TextField("Текст запроса")
    # Полный сырой JSON ответ OpenDota API.
    raw_payload = models.JSONField("Сырые данные", default=dict)
    # Нормализованные служебные метаданные dataset-а.
    metadata = models.JSONField("Метаданные", default=dict, blank=True)

    class Meta:
        """Мета-настройки модели сохраненных данных."""

        # Подписи модели в админке.
        verbose_name = "Saved dataset"
        verbose_name_plural = "Saved datasets"
        # Порядок: сначала свежие сохраненные результаты.
        ordering = ["-created_at"]

    def __str__(self):
        """Возвращает строковое представление сохраненного набора данных.

        Returns:
            str: Название dataset-а и дата создания.
        """

        # Инициализация форматированной даты создания для компактного вывода.
        created_label = self.created_at.strftime("%Y-%m-%d %H:%M")
        # Инициализация итоговой строки представления.
        title = f"{self.name} ({created_label})"
        return title
