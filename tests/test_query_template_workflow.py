"""Tests for favorite query template save/apply workflow."""

# Импорт reverse для построения URL query builder маршрутов.
from django.urls import reverse

# Импорт pytest для db mark.
import pytest

# Импорт модель параметра для настройки endpoint metadata.
from opendota_api.models import ApiParameterMetadata
# Импорт модель шаблонов запроса.
from query_builder.models import QueryTemplate

# Импорт тестовые фабрики.
from tests.factories import ApiEndpointFactory, ApiParameterFactory, QueryTemplateFactory


@pytest.mark.django_db
def test_save_template_view_persists_query_structure(client):
    """Проверяет сохранение шаблона с endpoint и параметрами запроса."""

    # Подготовка endpoint-а и обязательного path параметра.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_template_save")
    account_id = ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )

    # POST запрос сохранения избранного шаблона.
    response = client.post(
        reverse("query_builder:save_template"),
        data={
            "endpoint_id": endpoint.id,
            "name": "My Template",
            "description": "Описание",
            "is_favorite": "on",
            f"param_{account_id.id}": "101",
        },
    )

    assert response.status_code == 302
    template = QueryTemplate.objects.get(name="My Template")
    assert template.endpoint_id == endpoint.id
    assert template.path_params["account_id"] == 101


@pytest.mark.django_db
def test_apply_template_view_redirects_to_builder_with_prefill(client):
    """Проверяет редирект применения шаблона в конструктор с prefill параметрами."""

    # Подготовка шаблона, который будет применен в builder.
    template = QueryTemplateFactory()

    response = client.get(reverse("query_builder:apply_template", kwargs={"template_id": template.id}))

    assert response.status_code == 302
    assert f"endpoint={template.endpoint_id}" in response.url
    assert f"template={template.id}" in response.url
