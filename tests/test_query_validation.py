"""Tests for metadata-driven query validation service."""

# Импорт QueryDict для имитации POST payload формы конструктора.
from django.http import QueryDict

# Импорт ValidationError для проверки сценариев невалидного запроса.
from django.core.exceptions import ValidationError

# Импорт моделей метаданных для создания тестовых ограничений.
from opendota_api.models import ApiParameterConstraint, ApiParameterMetadata
# Импорт сервиса валидации запросов query builder.
from query_builder.services.query_validation import QueryValidationService

# Импорт фабрик моделей для изолированных unit/functional тестов.
from tests.factories import ApiEndpointFactory, ApiParameterConstraintFactory, ApiParameterFactory


import pytest


@pytest.mark.django_db
def test_validate_from_post_requires_path_parameter():
    """Проверяет, что обязательный path-параметр нельзя пропустить."""

    # Подготовка endpoint-а и обязательного path параметра.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_required_path")
    required_param = ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )

    # Подготовка пустого POST payload без обязательного path значения.
    payload = QueryDict("", mutable=True)

    # Проверка, что сервис бросает ValidationError.
    service = QueryValidationService()
    with pytest.raises(ValidationError) as exc_info:
        service.validate_from_post(endpoint=endpoint, post_data=payload)

    # Проверка ошибки в expected ключе поля.
    assert f"param_{required_param.id}" in exc_info.value.message_dict


@pytest.mark.django_db
def test_validate_from_post_handles_multi_values_and_enum():
    """Проверяет поддержку enum и множественных параметров валидации."""

    # Подготовка endpoint-а и набора параметров для теста.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_multi_enum")
    account_id = ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )
    sort = ApiParameterFactory(
        endpoint=endpoint,
        name="sort",
        location=ApiParameterMetadata.LOCATION_QUERY,
        data_type=ApiParameterMetadata.TYPE_STRING,
        enum_values=["date", "match_id"],
        required=False,
    )
    hero_id = ApiParameterFactory(
        endpoint=endpoint,
        name="hero_id",
        location=ApiParameterMetadata.LOCATION_QUERY,
        data_type=ApiParameterMetadata.TYPE_ARRAY,
        item_type="integer",
        allow_multiple=True,
        required=False,
    )

    # Формирование POST payload с корректными значениями параметров.
    payload = QueryDict("", mutable=True)
    payload.update({f"param_{account_id.id}": "12345", f"param_{sort.id}": "date"})
    payload.appendlist(f"param_{hero_id.id}", "1")
    payload.appendlist(f"param_{hero_id.id}", "2")

    # Запуск сервиса валидации и проверка нормализованного результата.
    validated = QueryValidationService().validate_from_post(endpoint=endpoint, post_data=payload)
    assert validated.path_params == {"account_id": 12345}
    assert validated.query_params["sort"] == "date"
    assert validated.query_params["hero_id"] == [1, 2]
    assert "/players/12345/matches" in validated.preview_url


@pytest.mark.django_db
def test_validate_from_post_applies_conflict_constraints():
    """Проверяет серверную валидацию конфликтующих параметров."""

    # Подготовка endpoint-а и конфликтующих query параметров.
    endpoint = ApiEndpointFactory(path="/matches", operation_id="op_conflict")
    source = ApiParameterFactory(
        endpoint=endpoint,
        name="league_id",
        location=ApiParameterMetadata.LOCATION_QUERY,
    )
    target = ApiParameterFactory(
        endpoint=endpoint,
        name="team_id",
        location=ApiParameterMetadata.LOCATION_QUERY,
    )

    # Создание ограничения конфликтов между параметрами.
    ApiParameterConstraintFactory(
        endpoint=endpoint,
        source_parameter=source,
        target_parameter=target,
        relation_type=ApiParameterConstraint.RELATION_CONFLICTS,
        message_ru="league_id конфликтует с team_id",
    )

    # Подготовка payload, где одновременно заданы конфликтующие параметры.
    payload = QueryDict("", mutable=True)
    payload.update({f"param_{source.id}": "10", f"param_{target.id}": "20"})

    # Проверка, что конфликт отлавливается на серверной валидации.
    with pytest.raises(ValidationError) as exc_info:
        QueryValidationService().validate_from_post(endpoint=endpoint, post_data=payload)

    assert "constraint_league_id_team_id" in exc_info.value.message_dict


@pytest.mark.django_db
def test_validate_manual_url_matches_endpoint_and_parses_params():
    """Проверяет manual URL fallback с разбором path/query параметров."""

    # Подготовка endpoint-а с path переменной account_id.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_manual_url")
    ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )
    ApiParameterFactory(
        endpoint=endpoint,
        name="limit",
        location=ApiParameterMetadata.LOCATION_QUERY,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
    )

    # Проверка корректного разбора ручного URL.
    validated = QueryValidationService().validate_from_manual_url(
        manual_url="https://api.opendota.com/api/players/42/matches?limit=5"
    )

    assert validated.endpoint.id == endpoint.id
    assert validated.path_params["account_id"] == "42"
    assert validated.query_params["limit"] == 5
