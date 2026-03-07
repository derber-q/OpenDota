"""Tests for scheduled query form validation rules."""

# Импорт pytest для работы с БД в формах.
import pytest

# Импорт модели параметра для создания metadata endpoint-а.
from opendota_api.models import ApiParameterMetadata
# Импорт форму ScheduledQueryForm.
from scheduled_queries.forms import ScheduledQueryForm
# Импорт модель ScheduledQuery для констант source/schedule типов.
from scheduled_queries.models import ScheduledQuery

# Импорт тестовые фабрики endpoint/template/parameter.
from tests.factories import ApiEndpointFactory, ApiParameterFactory, QueryTemplateFactory


@pytest.mark.django_db
def test_scheduled_query_form_valid_with_template_source():
    """Проверяет корректный сценарий создания расписания из шаблона."""

    # Подготовка endpoint-а и шаблона запроса.
    endpoint = ApiEndpointFactory(path="/heroes", operation_id="op_schedule_template")
    template = QueryTemplateFactory(endpoint=endpoint, query_params={"limit": 5}, path_params={})

    # Формирование валидного payload формы расписания.
    form = ScheduledQueryForm(
        data={
            "name": "Ежечасный герои",
            "description": "Описание",
            "is_active": "on",
            "schedule_type": ScheduledQuery.SCHEDULE_INTERVAL,
            "interval_value": 1,
            "interval_unit": ScheduledQuery.INTERVAL_HOURS,
            "cron_expression": "",
            "source_type": ScheduledQuery.SOURCE_TEMPLATE,
            "query_template": template.id,
            "manual_query_url": "",
        }
    )

    assert form.is_valid(), form.errors
    instance = form.save()
    assert instance.endpoint_id == endpoint.id
    assert instance.query_params == {"limit": 5}


@pytest.mark.django_db
def test_scheduled_query_form_invalid_with_unknown_manual_url():
    """Проверяет отказ формы при ручном URL, не совпадающем с metadata endpoint-ами."""

    # Подготовка metadata endpoint-а, который не совпадет с тестовым manual URL.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_schedule_manual")
    ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )

    # Формирование payload с manual URL, который не совпадает с известными endpoint-ами.
    form = ScheduledQueryForm(
        data={
            "name": "Некорректный URL",
            "description": "Описание",
            "is_active": "on",
            "schedule_type": ScheduledQuery.SCHEDULE_INTERVAL,
            "interval_value": 10,
            "interval_unit": ScheduledQuery.INTERVAL_MINUTES,
            "cron_expression": "",
            "source_type": ScheduledQuery.SOURCE_MANUAL,
            "query_template": "",
            "manual_query_url": "https://api.opendota.com/api/unknown/endpoint",
        }
    )

    assert not form.is_valid()
    assert "manual_query_url" in form.errors
