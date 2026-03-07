"""Context processors for shared navigation data."""

# Импорт datetime для вычисления обратного отсчета до следующего запуска.
from datetime import timedelta

# Импорт timezone для корректной работы с aware datetime.
from django.utils import timezone

# Импорт ApiUsageDashboardService для вывода сводки usage в шапке.
from opendota_api.services.usage import ApiUsageDashboardService
# Импорт ScheduledQuery для получения ближайшего активного запуска.
from scheduled_queries.models import ScheduledQuery


def navbar_context(request):
    """Формирует контекст верхней панели для всех страниц.

    Args:
        request: Текущий HTTP-запрос Django.

    Returns:
        dict: Данные о ближайшем автозапросе и usage-сводка.
    """

    # Инициализация текущего времени в timezone проекта.
    now = timezone.now()
    # Инициализация выборки ближайшего активного расписания.
    next_query = (
        ScheduledQuery.objects.filter(is_active=True, next_run_at__isnull=False)
        .order_by("next_run_at")
        .first()
    )
    # Инициализация секунд до следующего запуска для таймера в UI.
    seconds_to_next = None
    if next_query and next_query.next_run_at:
        # Вычисление дельты между ближайшим запуском и текущим временем.
        delta = next_query.next_run_at - now
        # Нормализация отрицательного значения в 0 для корректного отображения.
        seconds_to_next = max(int(delta.total_seconds()), 0)

    # Инициализация usage-сводки по всем обращениям к OpenDota API.
    usage_summary = ApiUsageDashboardService().build_summary(now=now)

    # Возврат контекста для base template.
    return {
        "navbar_next_query": next_query,
        "navbar_seconds_to_next": seconds_to_next,
        "navbar_usage_summary": usage_summary,
    }

