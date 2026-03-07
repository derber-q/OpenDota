"""Models for periodic scheduled query execution."""

# Импорт timedelta для расчета интервалов повторения.
from datetime import timedelta

# Импорт croniter для безопасного вычисления следующего cron-времени.
from croniter import croniter
# Импорт ValidationError для строгой валидации расписаний.
from django.core.exceptions import ValidationError
# Импорт models для ORM-описания расписаний и логов.
from django.db import models
# Импорт timezone для timezone-aware расчета дат запуска.
from django.utils import timezone

# Импорт TimeStampedModel для общих полей created/updated.
from core.models import TimeStampedModel


class ScheduledQuery(TimeStampedModel):
    """Регулярный автоматический запрос к OpenDota API."""

    SCHEDULE_INTERVAL = "interval"
    SCHEDULE_CRON = "cron"

    SCHEDULE_CHOICES = [
        (SCHEDULE_INTERVAL, "Интервал"),
        (SCHEDULE_CRON, "Cron"),
    ]

    INTERVAL_MINUTES = "minutes"
    INTERVAL_HOURS = "hours"
    INTERVAL_DAYS = "days"

    INTERVAL_CHOICES = [
        (INTERVAL_MINUTES, "Минуты"),
        (INTERVAL_HOURS, "Часы"),
        (INTERVAL_DAYS, "Дни"),
    ]

    SOURCE_TEMPLATE = "template"
    SOURCE_MANUAL = "manual"

    SOURCE_CHOICES = [
        (SOURCE_TEMPLATE, "Из шаблона"),
        (SOURCE_MANUAL, "Ручной URL"),
    ]

    # Пользовательское название регулярного запроса.
    name = models.CharField("Название", max_length=255)
    # Пользовательское описание данных, которые возвращает запрос.
    description = models.TextField("Описание", blank=True)
    # Флаг активности расписания.
    is_active = models.BooleanField("Активен", default=True)

    # Тип расписания: интервал или cron.
    schedule_type = models.CharField("Тип расписания", max_length=16, choices=SCHEDULE_CHOICES)
    # Величина интервала для interval-режима.
    interval_value = models.PositiveIntegerField("Интервал N", default=1)
    # Единица интервала для interval-режима.
    interval_unit = models.CharField("Единица интервала", max_length=16, choices=INTERVAL_CHOICES, default=INTERVAL_MINUTES)
    # Cron выражение для cron-режима.
    cron_expression = models.CharField("Cron выражение", max_length=100, blank=True)

    # Источник определения запроса: шаблон или ручной URL.
    source_type = models.CharField("Источник запроса", max_length=16, choices=SOURCE_CHOICES)
    # Ссылка на шаблон запроса при source_type=template.
    query_template = models.ForeignKey(
        "query_builder.QueryTemplate",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scheduled_queries",
        verbose_name="Шаблон запроса",
    )
    # Ручной URL запроса при source_type=manual.
    manual_query_url = models.TextField("Ручной URL", blank=True)
    # Endpoint для нормализованного выполнения расписания.
    endpoint = models.ForeignKey(
        "opendota_api.ApiEndpointMetadata",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scheduled_queries",
        verbose_name="Endpoint",
    )
    # Нормализованные path-параметры расписания.
    path_params = models.JSONField("Path параметры", default=dict, blank=True)
    # Нормализованные query-параметры расписания.
    query_params = models.JSONField("Query параметры", default=dict, blank=True)

    # Время последнего успешного/неуспешного запуска расписания.
    last_run_at = models.DateTimeField("Последний запуск", null=True, blank=True)
    # Время следующего запланированного запуска.
    next_run_at = models.DateTimeField("Следующий запуск", null=True, blank=True)
    # Текст последней ошибки исполнения.
    last_error = models.TextField("Последняя ошибка", blank=True)

    class Meta:
        """Мета-настройки модели регулярных запросов."""

        # Подписи модели для админки.
        verbose_name = "Scheduled query"
        verbose_name_plural = "Scheduled queries"
        # Сортировка по ближайшему запуску.
        ordering = ["next_run_at", "name"]

    def __str__(self):
        """Возвращает строковое представление расписания.

        Returns:
            str: Название расписания и информация о частоте.
        """

        # Инициализация краткой подписи расписания.
        title = f"{self.name} ({self.schedule_type})"
        return title

    def clean(self):
        """Валидирует согласованность полей расписания и источника запроса.

        Raises:
            ValidationError: При некорректном расписании или источнике запроса.
        """

        errors = {}

        # Проверка валидности interval-режима.
        if self.schedule_type == self.SCHEDULE_INTERVAL:
            if self.interval_value < 1:
                errors["interval_value"] = "Интервал должен быть >= 1."
            if self.interval_unit not in {self.INTERVAL_MINUTES, self.INTERVAL_HOURS, self.INTERVAL_DAYS}:
                errors["interval_unit"] = "Неподдерживаемая единица интервала."
            if self.cron_expression:
                errors["cron_expression"] = "Для interval-режима cron-выражение должно быть пустым."

        # Проверка валидности cron-режима.
        if self.schedule_type == self.SCHEDULE_CRON:
            if not self.cron_expression:
                errors["cron_expression"] = "Для cron-режима требуется cron-выражение."
            else:
                try:
                    croniter(self.cron_expression, timezone.now())
                except Exception as exc:  # pylint: disable=broad-exception-caught
                    errors["cron_expression"] = f"Некорректное cron-выражение: {exc}"

        # Проверка источника template/manual.
        if self.source_type == self.SOURCE_TEMPLATE and not self.query_template:
            errors["query_template"] = "Выберите шаблон запроса."

        if self.source_type == self.SOURCE_MANUAL and not self.manual_query_url:
            errors["manual_query_url"] = "Укажите ручной URL запроса."

        # Поднятие ValidationError при наличии собранных ошибок.
        if errors:
            raise ValidationError(errors)

    def calculate_next_run(self, *, reference_time=None) -> timezone.datetime:
        """Вычисляет следующее время запуска на основе текущей конфигурации.

        Args:
            reference_time: Опорное время для расчета (по умолчанию сейчас).

        Returns:
            datetime: Следующий момент запуска расписания.
        """

        # Инициализация базового времени для расчета следующего запуска.
        base_time = reference_time or timezone.now()

        # Логика интервалов N минут/часов/дней.
        if self.schedule_type == self.SCHEDULE_INTERVAL:
            if self.interval_unit == self.INTERVAL_MINUTES:
                delta = timedelta(minutes=self.interval_value)
            elif self.interval_unit == self.INTERVAL_HOURS:
                delta = timedelta(hours=self.interval_value)
            else:
                delta = timedelta(days=self.interval_value)
            return base_time + delta

        # Логика cron расписания с вычислением ближайшего валидного момента.
        iterator = croniter(self.cron_expression, base_time)
        next_value = iterator.get_next(timezone.datetime)
        # Нормализация timezone для возможного naive datetime от croniter.
        if timezone.is_naive(next_value):
            next_value = timezone.make_aware(next_value, timezone.get_current_timezone())
        return next_value


class ScheduledQueryExecutionLog(TimeStampedModel):
    """Журнал исполнений регулярных запросов."""

    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"
    STATUS_SKIPPED = "skipped"

    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Успешно"),
        (STATUS_FAILED, "Ошибка"),
        (STATUS_SKIPPED, "Пропущено"),
    ]

    # Ссылка на расписание, которое было выполнено.
    scheduled_query = models.ForeignKey(
        ScheduledQuery,
        on_delete=models.CASCADE,
        related_name="execution_logs",
        verbose_name="Регулярный запрос",
    )
    # Запланированное время запуска (для контроля идемпотентности).
    planned_for = models.DateTimeField("Запланировано на")
    # Фактическое время старта выполнения.
    started_at = models.DateTimeField("Старт", null=True, blank=True)
    # Фактическое время завершения выполнения.
    finished_at = models.DateTimeField("Завершено", null=True, blank=True)
    # Статус выполнения расписания.
    status = models.CharField("Статус", max_length=16, choices=STATUS_CHOICES)
    # Ссылка на факт выполнения запроса.
    query_execution = models.ForeignKey(
        "query_builder.QueryExecution",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scheduled_execution_logs",
        verbose_name="Исполнение запроса",
    )
    # Текст ошибки, если запуск завершился неуспешно.
    error_message = models.TextField("Ошибка", blank=True)

    class Meta:
        """Мета-настройки журнала запусков расписаний."""

        # Подписи модели в админке.
        verbose_name = "Scheduled execution log"
        verbose_name_plural = "Scheduled execution logs"
        # Уникальность planned_for в рамках одного расписания защищает от дублей.
        constraints = [
            models.UniqueConstraint(fields=["scheduled_query", "planned_for"], name="uniq_scheduled_planned_for"),
        ]
        # Сортировка журнала от новых к старым.
        ordering = ["-planned_for"]

    def __str__(self):
        """Возвращает строковое представление записи журнала запуска.

        Returns:
            str: Название расписания, planned_for и статус.
        """

        # Инициализация компактного описания записи журнала.
        title = f"{self.scheduled_query.name} | {self.planned_for:%Y-%m-%d %H:%M} | {self.status}"
        return title
