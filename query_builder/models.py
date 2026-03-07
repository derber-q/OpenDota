"""Domain models for query templates and query executions."""

# Импорт models для описания ORM-моделей query builder приложения.
from django.db import models

# Импорт TimeStampedModel для единых audit полей created/updated.
from core.models import TimeStampedModel


class QueryTemplate(TimeStampedModel):
    """Пользовательский шаблон (избранный запрос) для повторного использования."""

    # Название шаблона, понятное пользователю.
    name = models.CharField("Название шаблона", max_length=255)
    # Описание назначения шаблона.
    description = models.TextField("Описание", blank=True)
    # Ссылка на endpoint, для которого построен шаблон.
    endpoint = models.ForeignKey(
        "opendota_api.ApiEndpointMetadata",
        on_delete=models.CASCADE,
        related_name="query_templates",
        verbose_name="Endpoint",
    )
    # Сохраненные path-параметры шаблона.
    path_params = models.JSONField("Path параметры", default=dict, blank=True)
    # Сохраненные query-параметры шаблона.
    query_params = models.JSONField("Query параметры", default=dict, blank=True)
    # Кэш предпросмотра итогового URL для быстрого отображения.
    preview_url = models.TextField("Предпросмотр URL", blank=True)
    # Признак избранного шаблона (для быстрого доступа в UI).
    is_favorite = models.BooleanField("В избранном", default=True)

    class Meta:
        """Мета-настройки модели шаблонов запроса."""

        # Подписи модели для админки.
        verbose_name = "Query template"
        verbose_name_plural = "Query templates"
        # Единый порядок отображения шаблонов.
        ordering = ["-updated_at"]
        # Уникальность имени шаблона в пределах endpoint-а.
        constraints = [
            models.UniqueConstraint(fields=["name", "endpoint"], name="uniq_template_name_endpoint"),
        ]

    def __str__(self):
        """Возвращает человекочитаемое представление шаблона.

        Returns:
            str: Название шаблона и endpoint путь.
        """

        # Инициализация текста представления шаблона.
        title = f"{self.name} ({self.endpoint.path})"
        return title


class QueryExecution(TimeStampedModel):
    """Факт выполнения запроса к OpenDota API (ручного или автоматического)."""

    EXECUTION_TYPE_MANUAL = "manual"
    EXECUTION_TYPE_AUTOMATIC = "automatic"

    EXECUTION_TYPE_CHOICES = [
        (EXECUTION_TYPE_MANUAL, "Ручной"),
        (EXECUTION_TYPE_AUTOMATIC, "Автоматический"),
    ]

    # Endpoint, который использовался при выполнении запроса.
    endpoint = models.ForeignKey(
        "opendota_api.ApiEndpointMetadata",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="executions",
        verbose_name="Endpoint",
    )
    # Тип запуска выполнения запроса.
    execution_type = models.CharField("Тип запуска", max_length=16, choices=EXECUTION_TYPE_CHOICES)
    # Ссылка на шаблон, если запуск был выполнен из избранного запроса.
    query_template = models.ForeignKey(
        QueryTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="executions",
        verbose_name="Шаблон запроса",
    )
    # Ссылка на расписание, если запуск инициирован планировщиком.
    scheduled_query = models.ForeignKey(
        "scheduled_queries.ScheduledQuery",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="executions",
        verbose_name="Регулярный запрос",
    )
    # HTTP-метод выполненного запроса.
    request_method = models.CharField("HTTP метод", max_length=10, default="GET")
    # Шаблон пути endpoint-а, использованный при выполнении.
    request_path = models.CharField("Путь запроса", max_length=255)
    # Итоговый URL, отправленный в OpenDota.
    final_url = models.TextField("Итоговый URL")
    # Path-параметры фактического выполнения.
    path_params = models.JSONField("Path параметры", default=dict, blank=True)
    # Query-параметры фактического выполнения.
    query_params = models.JSONField("Query параметры", default=dict, blank=True)
    # HTTP-статус ответа.
    response_status = models.PositiveIntegerField("HTTP статус", null=True, blank=True)
    # Время выполнения запроса в миллисекундах.
    response_time_ms = models.PositiveIntegerField("Время выполнения (мс)", default=0)
    # Признак успешного выполнения запроса.
    is_success = models.BooleanField("Успешно", default=False)
    # Текст ошибки при неуспешном выполнении.
    error_message = models.TextField("Ошибка", blank=True)
    # Полный JSON-ответ OpenDota API.
    response_body = models.JSONField("Сырой JSON ответ", null=True, blank=True)
    # Сырые заголовки ответа OpenDota.
    response_headers = models.JSONField("Заголовки ответа", default=dict, blank=True)

    class Meta:
        """Мета-настройки модели фактов выполнения запросов."""

        # Подписи модели для админки.
        verbose_name = "Query execution"
        verbose_name_plural = "Query executions"
        # Сначала показывать последние исполнения.
        ordering = ["-created_at"]

    def __str__(self):
        """Возвращает короткую строку исполнения запроса.

        Returns:
            str: Сводка статуса, типа и URL.
        """

        # Инициализация безопасного статуса ответа для строкового вывода.
        status = self.response_status if self.response_status is not None else "-"
        # Инициализация текстового представления исполнения.
        title = f"{self.execution_type} | {status} | {self.final_url}"
        return title


class QueryImportMapping(TimeStampedModel):
    """Сохраненное правило импорта значений из БД в параметр запроса."""

    # Пользовательское имя правила импорта.
    name = models.CharField("Название правила", max_length=255)
    # Endpoint, для параметра которого предназначено правило.
    endpoint = models.ForeignKey(
        "opendota_api.ApiEndpointMetadata",
        on_delete=models.CASCADE,
        related_name="import_mappings",
        verbose_name="Endpoint",
    )
    # Имя целевого параметра endpoint-а.
    target_parameter_name = models.CharField("Целевой параметр", max_length=255)
    # Источник сохраненных данных для импорта.
    source_dataset = models.ForeignKey(
        "saved_data.SavedDataset",
        on_delete=models.CASCADE,
        related_name="import_mappings",
        verbose_name="Источник данных",
    )
    # JSON path для извлечения значения/массива.
    json_path = models.CharField("JSON путь", max_length=255)
    # Описание бизнес-смысла правила импорта.
    description = models.TextField("Описание", blank=True)

    class Meta:
        """Мета-настройки модели правил импорта."""

        # Подписи модели в admin.
        verbose_name = "Query import mapping"
        verbose_name_plural = "Query import mappings"
        # Стабильная сортировка списка правил.
        ordering = ["name"]

    def __str__(self):
        """Возвращает человекочитаемое представление правила импорта.

        Returns:
            str: Название правила и целевой параметр.
        """

        # Инициализация строкового представления mapping.
        title = f"{self.name} -> {self.target_parameter_name}"
        return title
