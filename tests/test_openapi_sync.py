"""Tests for OpenAPI metadata synchronization and coverage contracts."""

# Импорт call_command для тестирования management command синхронизации.
from django.core.management import call_command

# Импорт моделей метаданных OpenDota.
from opendota_api.models import ApiEndpointMetadata, ApiMetadataSyncLog, ApiParameterMetadata
# Импорт сервиса синхронизации OpenAPI.
from opendota_api.services.openapi_sync import OpenApiSyncService


import pytest


@pytest.mark.django_db
def test_openapi_sync_creates_endpoints_and_parameters(monkeypatch, openapi_sample_schema):
    """Проверяет создание endpoint-ов/параметров из sample OpenAPI схемы."""

    # Инициализация сервиса синхронизации для тестового прогона.
    service = OpenApiSyncService()
    # Подмена загрузки удаленной схемы локальной fixture-структурой.
    monkeypatch.setattr(service, "_download_schema", lambda: openapi_sample_schema)

    # Выполнение синхронизации metadata в тестовой БД.
    sync_log = service.sync()

    # Проверка статуса и количества синхронизированных endpoint-ов.
    assert sync_log.status == ApiMetadataSyncLog.STATUS_SUCCESS
    assert ApiEndpointMetadata.objects.filter(is_active=True).count() == 2

    # Проверка структуры endpoint-а с path/query параметрами.
    endpoint = ApiEndpointMetadata.objects.get(operation_id="get_players_account_id_matches")
    params = ApiParameterMetadata.objects.filter(endpoint=endpoint)
    assert params.count() == 4

    # Проверка обязательного path-параметра, импортированного через $ref.
    account_id = params.get(name="account_id")
    assert account_id.location == ApiParameterMetadata.LOCATION_PATH
    assert account_id.required is True
    assert account_id.data_type == ApiParameterMetadata.TYPE_INTEGER

    # Проверка array параметра со множественными значениями.
    hero_id = params.get(name="hero_id")
    assert hero_id.allow_multiple is True
    assert hero_id.data_type == ApiParameterMetadata.TYPE_ARRAY
    assert hero_id.item_type == "integer"


@pytest.mark.django_db
def test_sync_command_uses_service_and_writes_log(monkeypatch, openapi_sample_schema):
    """Проверяет работу management command `sync_opendota_metadata`."""

    # Подмена метода загрузки схемы на тестовый fixture JSON.
    monkeypatch.setattr(OpenApiSyncService, "_download_schema", lambda self: openapi_sample_schema)

    # Запуск management command синхронизации.
    call_command("sync_opendota_metadata")

    # Проверка, что журнал синхронизации создан.
    assert ApiMetadataSyncLog.objects.count() == 1
    assert ApiEndpointMetadata.objects.filter(operation_id="get_heroes").exists()


@pytest.mark.django_db
def test_metadata_contract_contains_key_endpoints(monkeypatch, openapi_sample_schema):
    """Contract-like тест: ключевые endpoint-ы должны присутствовать в metadata."""

    # Подготовка test sync сценария на fixture схеме.
    service = OpenApiSyncService()
    monkeypatch.setattr(service, "_download_schema", lambda: openapi_sample_schema)
    service.sync()

    # Проверка покрытия ключевых endpoint-ов, важных для дальнейшего развития UI.
    expected_operation_ids = {
        "get_players_account_id_matches",
        "get_heroes",
    }
    actual_operation_ids = set(ApiEndpointMetadata.objects.values_list("operation_id", flat=True))
    assert expected_operation_ids.issubset(actual_operation_ids)
