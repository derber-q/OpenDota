"""Tests for parameter presentation helpers used by query builder UI."""

# Импорт pytest для Django DB тестов.
import pytest

# Импорт helper-ов подготовки описаний параметров для UI.
from query_builder.services.parameter_presentation import (
    attach_parameter_ui_descriptions,
    get_parameter_short_description,
)
# Импорт фабрик endpoint и parameter метаданных.
from tests.factories import ApiEndpointFactory, ApiParameterFactory


@pytest.mark.django_db
def test_parameter_description_uses_curated_catalog_for_known_name():
    """Проверяет, что для известного параметра используется RU-каталог описаний."""

    # Инициализация endpoint-а и query параметра `limit` с EN metadata текстом.
    endpoint = ApiEndpointFactory(operation_id="get_players_by_account_id_select_matches")
    parameter = ApiParameterFactory(
        endpoint=endpoint,
        name="limit",
        description_ru="Number of matches to limit to",
        description="Number of matches to limit to",
    )

    # Получение итогового UI описания параметра.
    description_ru = get_parameter_short_description(endpoint=endpoint, parameter=parameter)

    assert description_ru == "Максимальное количество записей в ответе."


@pytest.mark.django_db
def test_parameter_description_uses_operation_specific_override():
    """Проверяет operation-specific описание для неоднозначного параметра `field`."""

    # Инициализация endpoint-а records с path параметром `field`.
    endpoint = ApiEndpointFactory(operation_id="get_records_by_field", path="/records/{field}")
    parameter = ApiParameterFactory(
        endpoint=endpoint,
        name="field",
        location="path",
        description_ru="Field name to query",
        description="Field name to query",
    )

    # Получение operation-specific текста описания.
    description_ru = get_parameter_short_description(endpoint=endpoint, parameter=parameter)

    assert description_ru == "Название метрики, по которой нужно показать рекорды."


@pytest.mark.django_db
def test_parameter_description_prefers_existing_cyrillic_text():
    """Проверяет приоритет уже локализованного текста description_ru в metadata."""

    # Инициализация параметра с пользовательским локализованным описанием.
    endpoint = ApiEndpointFactory(operation_id="get_teams")
    parameter = ApiParameterFactory(
        endpoint=endpoint,
        name="page",
        description_ru="Номер страницы для постраничной выдачи.",
        description="Page number",
    )

    # Получение описания параметра для UI.
    description_ru = get_parameter_short_description(endpoint=endpoint, parameter=parameter)

    assert description_ru == "Номер страницы для постраничной выдачи."


@pytest.mark.django_db
def test_attach_parameter_ui_descriptions_sets_template_field():
    """Проверяет, что batch-подготовка добавляет `ui_description_ru` всем параметрам."""

    # Инициализация endpoint-а и набора параметров для подготовки UI-контекста.
    endpoint = ApiEndpointFactory(operation_id="get_players_by_account_id_select_matches")
    parameter_limit = ApiParameterFactory(endpoint=endpoint, name="limit", description_ru="Number of matches to limit to")
    parameter_sort = ApiParameterFactory(endpoint=endpoint, name="sort", description_ru="Sort field")

    # Выполнение batch подготовки описаний для шаблона.
    prepared = attach_parameter_ui_descriptions(endpoint=endpoint, parameters=[parameter_limit, parameter_sort])

    assert len(prepared) == 2
    assert prepared[0].ui_description_ru
    assert prepared[1].ui_description_ru
