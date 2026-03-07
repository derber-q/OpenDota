"""Views for OpenDota API monitoring and metadata diagnostics."""

# Импорт Paginator для постраничного вывода usage-логов.
from django.core.paginator import Paginator
# Импорт render для шаблонного рендеринга HTML страниц.
from django.shortcuts import render

# Импорт модели usage-лога для таблицы мониторинга.
from opendota_api.models import ApiUsageLog
# Импорт сервиса сводной статистики API usage.
from opendota_api.services.usage import ApiUsageDashboardService


def usage_dashboard_view(request):
    """Отображает панель мониторинга использования OpenDota API.

    Args:
        request: Текущий HTTP-запрос пользователя.

    Returns:
        HttpResponse: Отрендеренная HTML страница панели мониторинга.
    """

    # Инициализация сервиса расчета dashboard-метрик.
    usage_service = ApiUsageDashboardService()
    # Построение сводной статистики usage-логов.
    summary = usage_service.build_summary()

    # Инициализация queryset последних usage-записей.
    logs_queryset = ApiUsageLog.objects.select_related("endpoint").order_by("-created_at")
    # Инициализация пагинатора для стабильного рендеринга больших журналов.
    paginator = Paginator(logs_queryset, 30)
    # Получение номера страницы из query string.
    page_number = request.GET.get("page")
    # Инициализация объекта текущей страницы.
    page_obj = paginator.get_page(page_number)

    # Формирование контекста шаблона мониторинга.
    context = {
        "summary": summary,
        "page_obj": page_obj,
    }
    return render(request, "opendota_api/usage_dashboard.html", context)
