"""Tests for JSON path value extraction and type normalization."""

# Импорт pytest для проверки исключений extraction helper функций.
import pytest

# Импорт сервисных функций извлечения и ошибок.
from saved_data.services.extraction import ExtractionError, ensure_expected_type, extract_values_by_path


def test_extract_values_by_path_returns_values_from_array_objects():
    """Проверяет извлечение списка значений по пути с `[*]`."""

    # Подготовка payload с массивом игроков.
    payload = {
        "players": [
            {"account_id": 1},
            {"account_id": 2},
            {"account_id": 3},
        ]
    }

    # Извлечение account_id из каждого элемента массива.
    values = extract_values_by_path(payload, "players[*].account_id")
    assert values == [1, 2, 3]


def test_extract_values_by_path_supports_index_access():
    """Проверяет доступ к конкретному индексу в массиве."""

    # Подготовка payload с вложенным массивом.
    payload = {
        "result": [
            {"id": "a"},
            {"id": "b"},
        ]
    }

    # Извлечение значения id из элемента с индексом 1.
    values = extract_values_by_path(payload, "result[1].id")
    assert values == ["b"]


def test_ensure_expected_type_raises_for_invalid_integer():
    """Проверяет отказ валидации при невозможности привести к integer."""

    with pytest.raises(ExtractionError):
        ensure_expected_type(["abc"], "integer")


def test_extract_values_by_path_rejects_empty_path():
    """Проверяет, что пустой JSON путь не допускается."""

    with pytest.raises(ExtractionError):
        extract_values_by_path({"a": 1}, "")
