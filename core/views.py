"""Core views placeholder."""

# Импорт HttpResponse для простого health-check endpoint при необходимости.
from django.http import HttpResponse


def healthcheck_view(request):
    """Возвращает простой текстовый health-check ответ.

    Args:
        request: Текущий HTTP-запрос Django.

    Returns:
        HttpResponse: Статусная строка сервиса.
    """

    # Инициализация текстового ответа о доступности сервиса.
    message = "ok"
    return HttpResponse(message)

