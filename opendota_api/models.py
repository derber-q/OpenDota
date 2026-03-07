"""Data models for OpenDota metadata and API usage logs."""

# Импорт models для объявления ORM-структуры таблиц Django.
from django.db import models

# Импорт TimeStampedModel как общей абстракции created/updated полей.
from core.models import TimeStampedModel


class ApiEndpointMetadata(TimeStampedModel):
    """Метаданные endpoint-а OpenDota API, синхронизированные из OpenAPI схемы."""

    # HTTP-метод endpoint-а (GET/POST/...) в верхнем регистре.
    method = models.CharField("HTTP метод", max_length=10)
    # URI-шаблон endpoint-а, например `/players/{account_id}/matches`.
    path = models.CharField("Путь endpoint-а", max_length=255)
    # Уникальный operationId из OpenAPI, если он определен.
    operation_id = models.CharField("Operation ID", max_length=255, unique=True)
    # Краткое название endpoint-а из документации.
    summary = models.CharField("Краткое описание", max_length=255, blank=True)
    # Полное описание endpoint-а (оригинал из OpenAPI).
    description = models.TextField("Описание", blank=True)
    # Русифицированное описание endpoint-а для UI (fallback: исходное описание).
    description_ru = models.TextField("Описание (RU)", blank=True)
    # Список тэгов endpoint-а из OpenAPI для группировки.
    tags = models.JSONField("Теги", default=list, blank=True)
    # Схема успешного ответа (например 200) для viewer и документации.
    response_schema = models.JSONField("Схема ответа", default=dict, blank=True)
    # Сырой operation-object из OpenAPI для аудита и расширений.
    raw_operation = models.JSONField("Сырой operation JSON", default=dict, blank=True)
    # Признак, что endpoint актуален в последней синхронизации.
    is_active = models.BooleanField("Активен", default=True)
    # Признак deprecated endpoint-а из OpenAPI.
    is_deprecated = models.BooleanField("Устаревший", default=False)

    class Meta:
        """Мета-настройки модели endpoint-ов."""

        # Русские подписи в admin.
        verbose_name = "OpenDota endpoint"
        verbose_name_plural = "OpenDota endpoints"
        # Единый порядок отображения endpoint-ов.
        ordering = ["path", "method"]
        # Уникальность пары метод+путь для защиты от дублей.
        constraints = [
            models.UniqueConstraint(fields=["method", "path"], name="uniq_endpoint_method_path"),
        ]

    def __str__(self):
        """Возвращает читаемое представление endpoint-а.

        Returns:
            str: Строка вида `GET /players/{account_id}`.
        """

        # Инициализация человекочитаемой строки endpoint-а.
        title = f"{self.method} {self.path}"
        return title


class ApiParameterMetadata(TimeStampedModel):
    """Метаданные параметра endpoint-а OpenDota API."""

    LOCATION_PATH = "path"
    LOCATION_QUERY = "query"
    LOCATION_HEADER = "header"
    LOCATION_COOKIE = "cookie"

    LOCATION_CHOICES = [
        (LOCATION_PATH, "Path"),
        (LOCATION_QUERY, "Query"),
        (LOCATION_HEADER, "Header"),
        (LOCATION_COOKIE, "Cookie"),
    ]

    TYPE_STRING = "string"
    TYPE_INTEGER = "integer"
    TYPE_NUMBER = "number"
    TYPE_BOOLEAN = "boolean"
    TYPE_ARRAY = "array"
    TYPE_OBJECT = "object"

    TYPE_CHOICES = [
        (TYPE_STRING, "String"),
        (TYPE_INTEGER, "Integer"),
        (TYPE_NUMBER, "Number"),
        (TYPE_BOOLEAN, "Boolean"),
        (TYPE_ARRAY, "Array"),
        (TYPE_OBJECT, "Object"),
    ]

    # Связь параметра с endpoint-ом.
    endpoint = models.ForeignKey(
        ApiEndpointMetadata,
        on_delete=models.CASCADE,
        related_name="parameters",
        verbose_name="Endpoint",
    )
    # Оригинальное имя параметра из OpenAPI.
    name = models.CharField("Имя параметра", max_length=255)
    # Машинный slug параметра для работы в UI/JS.
    slug = models.SlugField("Slug", max_length=255)
    # Местоположение параметра (`path`/`query`/...).
    location = models.CharField("Расположение", max_length=20, choices=LOCATION_CHOICES)
    # Текстовое описание параметра из OpenAPI.
    description = models.TextField("Описание", blank=True)
    # Русифицированное описание параметра для UI.
    description_ru = models.TextField("Описание (RU)", blank=True)
    # Флаг обязательности параметра.
    required = models.BooleanField("Обязательный", default=False)
    # Базовый тип параметра.
    data_type = models.CharField("Тип данных", max_length=32, choices=TYPE_CHOICES)
    # Тип элемента для array параметров.
    item_type = models.CharField("Тип элемента массива", max_length=32, blank=True)
    # Формат OpenAPI (int64/date-time/...) при наличии.
    data_format = models.CharField("Формат", max_length=64, blank=True)
    # Список enum-значений, если параметр ограничен перечислением.
    enum_values = models.JSONField("Enum значения", default=list, blank=True)
    # Значение по умолчанию, если оно задано в схеме.
    default_value = models.JSONField("Значение по умолчанию", null=True, blank=True)
    # Пример значения параметра.
    example_value = models.JSONField("Пример", null=True, blank=True)
    # Флаг параметра с несколькими значениями (array/repeated).
    allow_multiple = models.BooleanField("Допускает несколько значений", default=False)
    # Флаг nullable параметра.
    is_nullable = models.BooleanField("Допускает null", default=False)
    # Полная сырая схема параметра из OpenAPI.
    schema_raw = models.JSONField("Сырая схема", default=dict, blank=True)
    # Позиция для стабильной сортировки параметров в UI.
    position = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        """Мета-настройки параметров endpoint-а."""

        # Русские подписи модели для админки.
        verbose_name = "OpenDota parameter"
        verbose_name_plural = "OpenDota parameters"
        # Порядок: сначала обязательные, затем позиция и имя.
        ordering = ["endpoint", "-required", "position", "name"]
        # Уникальность параметра внутри endpoint-а.
        constraints = [
            models.UniqueConstraint(
                fields=["endpoint", "name", "location"],
                name="uniq_parameter_endpoint_name_location",
            ),
        ]

    def __str__(self):
        """Возвращает читаемое представление параметра.

        Returns:
            str: Строка вида `query: hero_id (GET /heroes)`.
        """

        # Инициализация строки представления параметра для списков/admin.
        title = f"{self.location}: {self.name} ({self.endpoint})"
        return title


class ApiParameterConstraint(TimeStampedModel):
    """Бизнес-ограничения между параметрами endpoint-а, не выраженные напрямую в OpenAPI."""

    RELATION_CONFLICTS = "conflicts"
    RELATION_REQUIRES = "requires"

    RELATION_CHOICES = [
        (RELATION_CONFLICTS, "Конфликтует с"),
        (RELATION_REQUIRES, "Требует"),
    ]

    # Endpoint, в рамках которого действует ограничение.
    endpoint = models.ForeignKey(
        ApiEndpointMetadata,
        on_delete=models.CASCADE,
        related_name="constraints",
        verbose_name="Endpoint",
    )
    # Источник ограничения (когда выбран этот параметр).
    source_parameter = models.ForeignKey(
        ApiParameterMetadata,
        on_delete=models.CASCADE,
        related_name="source_constraints",
        verbose_name="Исходный параметр",
    )
    # Целевой параметр ограничения (конфликт/зависимость).
    target_parameter = models.ForeignKey(
        ApiParameterMetadata,
        on_delete=models.CASCADE,
        related_name="target_constraints",
        verbose_name="Целевой параметр",
    )
    # Тип отношения между параметрами.
    relation_type = models.CharField("Тип ограничения", max_length=32, choices=RELATION_CHOICES)
    # Список значений source_parameter, при которых срабатывает ограничение.
    source_values = models.JSONField("Значения-триггеры", default=list, blank=True)
    # Сообщение ограничения для UI/валидации.
    message_ru = models.CharField("Сообщение (RU)", max_length=255, blank=True)
    # Сырой JSON с дополнительными данными ограничения.
    metadata = models.JSONField("Дополнительные метаданные", default=dict, blank=True)

    class Meta:
        """Мета-настройки модели ограничений параметров."""

        # Русские подписи в админке.
        verbose_name = "OpenDota parameter constraint"
        verbose_name_plural = "OpenDota parameter constraints"
        # Защита от дублирования одинаковых правил.
        constraints = [
            models.UniqueConstraint(
                fields=["endpoint", "source_parameter", "target_parameter", "relation_type"],
                name="uniq_parameter_constraint_relation",
            ),
        ]

    def __str__(self):
        """Возвращает строку ограничения между параметрами.

        Returns:
            str: Строка вида `hero_id conflicts with league_id`.
        """

        # Инициализация читаемого текста ограничения.
        title = f"{self.source_parameter.name} {self.relation_type} {self.target_parameter.name}"
        return title


class ApiMetadataSyncLog(TimeStampedModel):
    """Журнал синхронизации OpenAPI метаданных OpenDota."""

    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"

    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Успешно"),
        (STATUS_FAILED, "Ошибка"),
    ]

    # URL-источник, откуда была загружена OpenAPI схема.
    source_url = models.URLField("Источник схемы")
    # Версия OpenAPI/данных из info.version.
    openapi_version = models.CharField("Версия API", max_length=64, blank=True)
    # Количество endpoint-ов после синхронизации.
    endpoint_count = models.PositiveIntegerField("Количество endpoint-ов", default=0)
    # Количество параметров после синхронизации.
    parameter_count = models.PositiveIntegerField("Количество параметров", default=0)
    # Статус завершения синхронизации.
    status = models.CharField("Статус", max_length=16, choices=STATUS_CHOICES)
    # Текст ошибки при неуспешной синхронизации.
    error_message = models.TextField("Текст ошибки", blank=True)
    # SHA256 checksum исходного JSON для контроля изменений.
    payload_checksum = models.CharField("Checksum", max_length=128, blank=True)

    class Meta:
        """Мета-настройки журнала синхронизации."""

        # Русские подписи модели.
        verbose_name = "OpenDota metadata sync log"
        verbose_name_plural = "OpenDota metadata sync logs"
        # Сначала показываем последние записи.
        ordering = ["-created_at"]

    def __str__(self):
        """Возвращает строку журнала синхронизации.

        Returns:
            str: Сводка статуса и версии API.
        """

        # Инициализация строки представления записи синхронизации.
        title = f"{self.status} | {self.openapi_version or '-'} | {self.created_at:%Y-%m-%d %H:%M}"
        return title


class ApiUsageLog(TimeStampedModel):
    """Журнал всех запросов к OpenDota API для мониторинга лимитов и ошибок."""

    RUN_TYPE_MANUAL = "manual"
    RUN_TYPE_AUTOMATIC = "automatic"
    RUN_TYPE_METADATA = "metadata_sync"

    RUN_TYPE_CHOICES = [
        (RUN_TYPE_MANUAL, "Ручной"),
        (RUN_TYPE_AUTOMATIC, "Автоматический"),
        (RUN_TYPE_METADATA, "Служебный"),
    ]

    # Тип запуска запроса (ручной/автоматический/служебный).
    run_type = models.CharField("Тип запуска", max_length=24, choices=RUN_TYPE_CHOICES)
    # Связанный endpoint метаданных (если удалось определить).
    endpoint = models.ForeignKey(
        ApiEndpointMetadata,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_logs",
        verbose_name="Endpoint",
    )
    # Полный URL запроса, реально отправленный во внешний API.
    request_url = models.TextField("Итоговый URL")
    # HTTP-метод запроса.
    http_method = models.CharField("HTTP метод", max_length=10, default="GET")
    # Query-параметры в нормализованном JSON-виде.
    query_params = models.JSONField("Query параметры", default=dict, blank=True)
    # Признак использования API key в данном запросе.
    used_api_key = models.BooleanField("Использован API key", default=False)
    # HTTP статус ответа OpenDota.
    response_status = models.PositiveIntegerField("HTTP статус", null=True, blank=True)
    # Длительность выполнения запроса в миллисекундах.
    duration_ms = models.PositiveIntegerField("Время выполнения (мс)", default=0)
    # Флаг успешного ответа (2xx).
    success = models.BooleanField("Успех", default=False)
    # Текст ошибки при сетевой/валидационной/HTTP проблеме.
    error_message = models.TextField("Ошибка", blank=True)
    # Оставшийся лимит на минуту из заголовков ответа, если присутствует.
    rate_limit_remaining_minute = models.IntegerField("Остаток лимита (минута)", null=True, blank=True)
    # Оставшийся лимит на день из заголовков ответа, если присутствует.
    rate_limit_remaining_day = models.IntegerField("Остаток лимита (день)", null=True, blank=True)
    # Сырые заголовки лимитов для последующего анализа.
    rate_limit_payload = models.JSONField("Сырые лимитные заголовки", default=dict, blank=True)

    class Meta:
        """Мета-настройки журнала API usage."""

        # Русские подписи в админке.
        verbose_name = "OpenDota API usage log"
        verbose_name_plural = "OpenDota API usage logs"
        # Сначала показываем последние обращения к API.
        ordering = ["-created_at"]
        # Индексы для быстрого построения dashboard по времени и типу запуска.
        indexes = [
            models.Index(fields=["created_at"], name="idx_usage_created_at"),
            models.Index(fields=["run_type", "created_at"], name="idx_usage_run_type_created_at"),
        ]

    def __str__(self):
        """Возвращает краткое представление usage записи.

        Returns:
            str: Строка вида `manual 200 GET /heroes`.
        """

        # Инициализация безопасного статуса для строкового представления.
        status = self.response_status if self.response_status is not None else "-"
        # Инициализация сжатой записи о вызове API.
        title = f"{self.run_type} {status} {self.http_method} {self.request_url}"
        return title

