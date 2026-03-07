"""Model-level tests for critical domain behavior."""

# Импорт timedelta для проверки вычисления интервалов next_run.
from datetime import timedelta

# Импорт timezone для теста datetime calculations.
from django.utils import timezone

# Импорт pytest для django db mark.
import pytest

# Импорт модели расписания.
from scheduled_queries.models import ScheduledQuery

# Импорт factory ScheduledQuery для создания тестового объекта.
from tests.factories import ScheduledQueryFactory


@pytest.mark.django_db
def test_scheduled_query_calculate_next_run_interval_minutes():
    """Проверяет расчет next_run_at для interval-режима в минутах."""

    # Подготовка interval расписания каждые 15 минут.
    scheduled_query = ScheduledQueryFactory(
        schedule_type=ScheduledQuery.SCHEDULE_INTERVAL,
        interval_value=15,
        interval_unit=ScheduledQuery.INTERVAL_MINUTES,
    )

    # Фиксация опорного времени расчета.
    reference_time = timezone.now()
    next_run_at = scheduled_query.calculate_next_run(reference_time=reference_time)

    assert next_run_at == reference_time + timedelta(minutes=15)


@pytest.mark.django_db
def test_scheduled_query_calculate_next_run_cron():
    """Проверяет расчет next_run_at для cron режима."""

    # Подготовка cron расписания каждые 30 минут.
    scheduled_query = ScheduledQueryFactory(
        schedule_type=ScheduledQuery.SCHEDULE_CRON,
        cron_expression="*/30 * * * *",
        interval_value=1,
        interval_unit=ScheduledQuery.INTERVAL_MINUTES,
    )

    # Фиксация reference времени на ровной отметке часа.
    reference_time = timezone.now().replace(minute=0, second=0, microsecond=0)
    next_run_at = scheduled_query.calculate_next_run(reference_time=reference_time)

    assert next_run_at > reference_time
