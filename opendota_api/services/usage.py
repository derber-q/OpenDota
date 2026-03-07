"""Usage metrics service for OpenDota API monitoring dashboard."""

# Импорт timedelta для окон агрегации usage метрик.
from datetime import timedelta

# Импорт settings для настройки окна расчета производных метрик.
from django.conf import settings
# Импорт Count/Q для агрегации и условных подсчетов.
from django.db.models import Count, Q
# Импорт timezone для корректной работы с aware datetime.
from django.utils import timezone

# Импорт модели usage-лога для расчетов dashboard.
from opendota_api.models import ApiUsageLog


class ApiUsageDashboardService:
    """Сервис агрегации метрик использования OpenDota API."""

    def build_summary(self, *, now=None) -> dict:
        """Строит сводку usage метрик для UI-панели мониторинга.

        Args:
            now: Опциональная текущая дата/время для тестируемых расчетов.

        Returns:
            dict: Словарь со статистикой вызовов, лимитов и производных значений.
        """

        # Инициализация текущего времени для расчетов окон агрегирования.
        current_time = now or timezone.now()
        # Инициализация времени начала окна «последний час».
        one_hour_ago = current_time - timedelta(hours=1)
        # Инициализация времени начала производного «дневного» окна.
        derived_window_hours = settings.API_USAGE_DERIVED_DAILY_WINDOW_HOURS
        derived_window_start = current_time - timedelta(hours=derived_window_hours)

        # Инициализация queryset usage-логов за последний час.
        last_hour_qs = ApiUsageLog.objects.filter(created_at__gte=one_hour_ago)
        # Инициализация queryset usage-логов за производное дневное окно.
        derived_window_qs = ApiUsageLog.objects.filter(created_at__gte=derived_window_start)

        # Агрегация totals/успехов/ошибок за последний час.
        hour_stats = last_hour_qs.aggregate(
            total=Count("id"),
            successful=Count("id", filter=Q(success=True)),
            failed=Count("id", filter=Q(success=False)),
            manual=Count("id", filter=Q(run_type=ApiUsageLog.RUN_TYPE_MANUAL)),
            automatic=Count("id", filter=Q(run_type=ApiUsageLog.RUN_TYPE_AUTOMATIC)),
        )

        # Инициализация последней записи с данными rate-limit заголовков.
        latest_with_limits = (
            ApiUsageLog.objects.exclude(rate_limit_payload={})
            .order_by("-created_at")
            .first()
        )

        # Инициализация официальных лимитов на основе фактических HTTP-заголовков ответа.
        official_limits = {
            "remaining_minute": latest_with_limits.rate_limit_remaining_minute if latest_with_limits else None,
            "remaining_day": latest_with_limits.rate_limit_remaining_day if latest_with_limits else None,
            "captured_at": latest_with_limits.created_at if latest_with_limits else None,
            "source": "HTTP response headers",
            "is_official": True,
        }

        # Инициализация количества вызовов в производном дневном окне приложения.
        derived_daily_calls = derived_window_qs.count()

        # Инициализация расчетной производной емкости вызовов в сутки (если day лимит не прислан).
        derived_daily_capacity = None
        if official_limits["remaining_day"] is None and official_limits["remaining_minute"] is not None:
            # Простая производная оценка: минутный остаток * 60 * 24.
            derived_daily_capacity = official_limits["remaining_minute"] * 60 * 24

        # Расчет процента успешности в последнем часе.
        total_hour_calls = hour_stats["total"] or 0
        success_rate_percent = 0.0
        if total_hour_calls > 0:
            success_rate_percent = round((hour_stats["successful"] / total_hour_calls) * 100, 2)

        # Формирование итоговой структуры usage dashboard.
        summary = {
            "last_hour": {
                "total": total_hour_calls,
                "successful": hour_stats["successful"] or 0,
                "failed": hour_stats["failed"] or 0,
                "manual": hour_stats["manual"] or 0,
                "automatic": hour_stats["automatic"] or 0,
                "success_rate_percent": success_rate_percent,
            },
            "official_limits": official_limits,
            "derived": {
                "window_hours": derived_window_hours,
                "calls_in_window": derived_daily_calls,
                "estimated_daily_capacity": derived_daily_capacity,
                "note": (
                    "Производная оценка приложения, не официальный лимит OpenDota API."
                    if derived_daily_capacity is not None
                    else "Официальный дневной лимит получен из заголовков ответа."
                ),
            },
        }
        return summary
