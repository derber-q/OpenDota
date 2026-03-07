"""Tests for OpenDota HTTP client behavior, logging and safety."""

# Импорт SimpleNamespace для компактной подмены response объекта.
from types import SimpleNamespace

# Импорт pytest для db mark и проверки исключений.
import pytest

# Импорт модели usage логов для проверки записи вызовов.
from opendota_api.models import ApiUsageLog
# Импорт HTTP client и доменного исключения.
from opendota_api.services.client import OpenDotaClientError, OpenDotaHttpClient

# Импорт endpoint factory.
from tests.factories import ApiEndpointFactory


@pytest.mark.django_db
def test_client_logs_success_and_masks_api_key(monkeypatch, settings):
    """Проверяет успешный вызов клиента и маскирование api_key в логах/URL."""

    # Настройка API key в test settings.
    settings.OPENDOTA_API_KEY = "secret-key-value"

    # Подготовка тестового endpoint-а.
    endpoint = ApiEndpointFactory(path="/heroes", operation_id="op_client_mask")

    # Создание fake response объекта requests API.
    fake_response = SimpleNamespace(
        status_code=200,
        headers={
            "X-Rate-Limit-Remaining-Minute": "58",
            "X-Rate-Limit-Remaining-Day": "1200",
        },
        url="https://api.opendota.com/api/heroes?api_key=secret-key-value",
        json=lambda: [{"id": 1}],
    )

    # Подмена session.request на возврат fake response.
    client = OpenDotaHttpClient()
    monkeypatch.setattr(client.session, "request", lambda **kwargs: fake_response)

    # Выполнение тестового запроса через клиент.
    result = client.request(path="/heroes", method="GET", endpoint=endpoint, run_type=ApiUsageLog.RUN_TYPE_MANUAL)

    assert result["status_code"] == 200
    assert "api_key=%2A%2A%2A" in result["url"]

    # Проверка usage-лога на маскировку ключа и заполнение лимитов.
    usage_log = ApiUsageLog.objects.latest("created_at")
    assert usage_log.query_params["api_key"] == "***"
    assert usage_log.rate_limit_remaining_minute == 58


@pytest.mark.django_db
def test_client_raises_error_on_http_status(monkeypatch):
    """Проверяет выброс OpenDotaClientError при HTTP статусе >= 400."""

    # Создание fake response с ошибочным HTTP кодом.
    fake_response = SimpleNamespace(
        status_code=500,
        headers={},
        url="https://api.opendota.com/api/heroes",
        json=lambda: {"error": "server"},
    )

    # Подмена session.request на возврат ошибочного ответа.
    client = OpenDotaHttpClient()
    monkeypatch.setattr(client.session, "request", lambda **kwargs: fake_response)

    with pytest.raises(OpenDotaClientError):
        client.request(path="/heroes", method="GET", endpoint=None, run_type=ApiUsageLog.RUN_TYPE_MANUAL)

    # Проверка записи неуспешного usage-лога.
    usage_log = ApiUsageLog.objects.latest("created_at")
    assert usage_log.success is False
