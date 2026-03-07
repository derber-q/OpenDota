"""Tests for API usage dashboard calculations."""

# Импорт timedelta для создания логов в разных временных окнах.
from datetime import timedelta

# Импорт timezone для корректного формирования created_at в тестах.
from django.utils import timezone

# Импорт pytest для db mark.
import pytest

# Импорт модели usage логов и сервиса агрегации dashboard.
from opendota_api.models import ApiUsageLog
from opendota_api.services.usage import ApiUsageDashboardService

# Импорт фабрики usage логов.
from tests.factories import ApiUsageLogFactory


@pytest.mark.django_db
def test_usage_dashboard_aggregates_last_hour_stats():
    """Проверяет агрегирование manual/automatic/success/error метрик за последний час."""

    # Создаем успешный ручной вызов в последнем часе.
    ApiUsageLogFactory(
        run_type=ApiUsageLog.RUN_TYPE_MANUAL,
        success=True,
        response_status=200,
        duration_ms=120,
    )
    # Создаем неуспешный автоматический вызов в последнем часе.
    ApiUsageLogFactory(
        run_type=ApiUsageLog.RUN_TYPE_AUTOMATIC,
        success=False,
        response_status=500,
        duration_ms=350,
    )

    # Строим dashboard summary.
    summary = ApiUsageDashboardService().build_summary(now=timezone.now())

    assert summary["last_hour"]["total"] == 2
    assert summary["last_hour"]["successful"] == 1
    assert summary["last_hour"]["failed"] == 1
    assert summary["last_hour"]["manual"] == 1
    assert summary["last_hour"]["automatic"] == 1


@pytest.mark.django_db
def test_usage_dashboard_builds_derived_metrics_if_day_limit_missing():
    """Проверяет расчет производных метрик при отсутствии официального day limit."""

    # Создаем usage лог без day лимита, но с minute лимитом.
    usage_log = ApiUsageLogFactory(rate_limit_remaining_minute=30, rate_limit_remaining_day=None)

    # Смещаем created_at лога в пределах расчетного окна.
    usage_log.created_at = timezone.now() - timedelta(hours=1)
    usage_log.save(update_fields=["created_at"])

    # Получаем summary dashboard с expected derived daily capacity.
    summary = ApiUsageDashboardService().build_summary(now=timezone.now())

    assert summary["official_limits"]["remaining_minute"] == 30
    assert summary["official_limits"]["remaining_day"] is None
    assert summary["derived"]["estimated_daily_capacity"] == 30 * 60 * 24
