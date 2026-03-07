"""Integration tests for scheduled queries web views."""

# Импорт reverse для формирования URL маршрутов scheduled_queries.
from django.urls import reverse

# Импорт pytest для работы с БД.
import pytest

# Импорт модель параметра для подготовки metadata endpoint-а под manual URL.
from opendota_api.models import ApiParameterMetadata
# Импорт модель ScheduledQuery для констант source/schedule типов.
from scheduled_queries.models import ScheduledQuery

# Импорт фабрик endpoint/parameters/template/scheduled.
from tests.factories import ApiEndpointFactory, ApiParameterFactory, QueryTemplateFactory, ScheduledQueryFactory


@pytest.mark.django_db
def test_scheduled_list_view_renders(client):
    """Проверяет, что экран списка регулярных запросов открывается корректно."""

    # Подготовка одной записи расписания для таблицы списка.
    ScheduledQueryFactory(name="Auto heroes")

    response = client.get(reverse("scheduled_queries:list"))

    assert response.status_code == 200
    assert "Auto heroes" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_scheduled_create_view_creates_query_from_template(client):
    """Проверяет создание регулярного запроса через форму template источника."""

    # Подготовка endpoint-а и шаблона запроса.
    endpoint = ApiEndpointFactory(path="/heroes", operation_id="op_schedule_view_create")
    template = QueryTemplateFactory(endpoint=endpoint)

    # Выполнение POST запроса создания расписания.
    response = client.post(
        reverse("scheduled_queries:create"),
        data={
            "name": "Авто герои",
            "description": "Описание",
            "is_active": "on",
            "schedule_type": ScheduledQuery.SCHEDULE_INTERVAL,
            "interval_value": 2,
            "interval_unit": ScheduledQuery.INTERVAL_HOURS,
            "cron_expression": "",
            "source_type": ScheduledQuery.SOURCE_TEMPLATE,
            "query_template": template.id,
            "manual_query_url": "",
        },
    )

    assert response.status_code == 302
    assert ScheduledQuery.objects.filter(name="Авто герои").exists()


@pytest.mark.django_db
def test_scheduled_toggle_view_switches_active_flag(client):
    """Проверяет переключение активности регулярного запроса."""

    # Подготовка исходно активной записи расписания.
    scheduled_query = ScheduledQueryFactory(is_active=True)

    # Выполнение POST переключения активности.
    response = client.post(reverse("scheduled_queries:toggle", kwargs={"scheduled_query_id": scheduled_query.id}))

    assert response.status_code == 302
    scheduled_query.refresh_from_db()
    assert scheduled_query.is_active is False


@pytest.mark.django_db
def test_scheduled_create_view_validates_manual_url(client):
    """Проверяет создание расписания из ручного URL с metadata валидацией."""

    # Подготовка endpoint-а и обязательного path параметра для manual URL matching.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_schedule_view_manual")
    ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        required=True,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
    )

    # Создание записи по валидному ручному URL.
    response = client.post(
        reverse("scheduled_queries:create"),
        data={
            "name": "Manual URL schedule",
            "description": "Описание",
            "is_active": "on",
            "schedule_type": ScheduledQuery.SCHEDULE_INTERVAL,
            "interval_value": 10,
            "interval_unit": ScheduledQuery.INTERVAL_MINUTES,
            "cron_expression": "",
            "source_type": ScheduledQuery.SOURCE_MANUAL,
            "query_template": "",
            "manual_query_url": "https://api.opendota.com/api/players/55/matches?limit=1",
        },
    )

    assert response.status_code == 302
    assert ScheduledQuery.objects.filter(name="Manual URL schedule").exists()
