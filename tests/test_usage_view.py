"""Tests for OpenDota usage dashboard view rendering."""

# Импорт reverse для генерации URL monitoring страницы.
from django.urls import reverse

# Импорт pytest для django db mark.
import pytest

# Импорт фабрики usage логов.
from tests.factories import ApiUsageLogFactory


@pytest.mark.django_db
def test_usage_dashboard_view_renders_summary(client):
    """Проверяет рендер страницы мониторинга и таблицы usage логов."""

    # Создание usage лога для заполнения таблицы мониторинга.
    ApiUsageLogFactory()

    # Выполнение GET запроса к monitoring dashboard.
    response = client.get(reverse("opendota_api:usage_dashboard"))

    assert response.status_code == 200
    page_html = response.content.decode("utf-8")
    assert "Мониторинг лимитов" in page_html
    assert "Журнал обращений к OpenDota API" in page_html
