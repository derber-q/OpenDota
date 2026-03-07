"""Tests for endpoint presentation helpers used by query builder UI."""

# Импорт pytest для работы с Django DB фикстурами.
import pytest

# Импорт helper-ов построения endpoint-описаний и labels для UI.
from query_builder.services.endpoint_presentation import (
    build_endpoint_choice_label,
    get_endpoint_short_description,
)
# Импорт фабрики endpoint-а для создания metadata объектов в тестах.
from tests.factories import ApiEndpointFactory


@pytest.mark.django_db
def test_description_uses_curated_operation_catalog_for_non_localized_metadata():
    """Проверяет, что описание берется из каталога operation_id при EN metadata."""

    # Инициализация endpoint-а с operation_id из официальной схемы OpenDota.
    endpoint = ApiEndpointFactory(
        operation_id="get_players_by_account_id_select_matches",
        path="/players/{account_id}/matches",
        description_ru="GET /players/{account_id}/matches",
        summary="GET /players/{account_id}/matches",
    )

    # Получение итогового краткого описания для UI.
    description_ru = get_endpoint_short_description(endpoint=endpoint)

    assert description_ru == "История матчей игрока с возможностью фильтрации."


@pytest.mark.django_db
def test_description_prefers_existing_localized_metadata_text():
    """Проверяет приоритет уже локализованного description_ru из metadata."""

    # Инициализация endpoint-а с пользовательским локализованным описанием.
    endpoint = ApiEndpointFactory(
        operation_id="get_players_by_account_id",
        description_ru="Профиль игрока с основными данными аккаунта.",
    )

    # Получение краткого описания endpoint-а.
    description_ru = get_endpoint_short_description(endpoint=endpoint)

    assert description_ru == "Профиль игрока с основными данными аккаунта."


@pytest.mark.django_db
def test_description_uses_path_fallback_for_unknown_operation():
    """Проверяет fallback по path, если operation_id отсутствует в каталоге."""

    # Инициализация endpoint-а с неизвестным operation_id и подходящим path.
    endpoint = ApiEndpointFactory(
        operation_id="custom_operation_for_local_extension",
        path="/players/{account_id}/custom",
        description_ru="GET /players/{account_id}/custom",
        summary="GET /players/{account_id}/custom",
    )

    # Получение fallback-описания по префиксу path.
    description_ru = get_endpoint_short_description(endpoint=endpoint)

    assert description_ru == "Данные и статистика по выбранному игроку."


@pytest.mark.django_db
def test_choice_label_contains_human_friendly_russian_text():
    """Проверяет, что label для dropdown включает понятное русское описание."""

    # Инициализация endpoint-а из официального каталога operation_id.
    endpoint = ApiEndpointFactory(
        method="GET",
        path="/heroes",
        operation_id="get_heroes",
        description_ru="GET /heroes",
        summary="GET /heroes",
    )

    # Построение label endpoint-а для select options.
    label = build_endpoint_choice_label(endpoint=endpoint)

    assert label == "GET /heroes — Справочник всех героев Dota 2."
