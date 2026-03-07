"""Utilities for extracting values from saved JSON payload by JSON-like path."""

# Импорт re для разбора токенов вида field[*] или field[0].
import re
# Импорт typing для аннотаций структур extraction результата.
from typing import Any

# Регулярное выражение для парсинга токена с индексом/звездочкой.
TOKEN_WITH_INDEX_PATTERN = re.compile(r"^(?P<name>[^\[]+)\[(?P<index>\*|\d+)\]$")


class ExtractionError(ValueError):
    """Исключение для ошибок извлечения данных из JSON по пути."""


def extract_values_by_path(payload: Any, path: str) -> list[Any]:
    """Извлекает значения из JSON payload по dot-path с поддержкой массивов.

    Поддерживаемые форматы:
    - `field.subfield`
    - `field[0].id`
    - `field[*].id`
    - `*.id` (если текущий узел — список или dict)

    Args:
        payload: Исходный JSON (dict/list/scalar).
        path: Путь извлечения значений.

    Returns:
        list[Any]: Список извлеченных значений (может быть пустым).

    Raises:
        ExtractionError: При некорректном формате пути.
    """

    # Нормализация и базовая валидация входного path.
    normalized_path = path.strip()
    if not normalized_path:
        raise ExtractionError("JSON путь не должен быть пустым.")

    # Разбиение path на токены по точке.
    tokens = [token.strip() for token in normalized_path.split(".") if token.strip()]
    # Инициализация текущего набора узлов (начинаем с корня payload).
    current_nodes: list[Any] = [payload]

    # Последовательный проход по токенам пути.
    for token in tokens:
        # Инициализация следующего уровня узлов после обработки текущего токена.
        next_nodes: list[Any] = []
        for node in current_nodes:
            # Расширение узла согласно правилу текущего токена.
            extracted = _extract_from_node(node=node, token=token)
            next_nodes.extend(extracted)
        # Обновление текущего набора узлов.
        current_nodes = next_nodes

    # Финальная нормализация результата: раскрытие вложенных одноуровневых списков.
    flattened_results: list[Any] = []
    for value in current_nodes:
        if isinstance(value, list):
            flattened_results.extend(value)
        else:
            flattened_results.append(value)
    return flattened_results


def ensure_expected_type(values: list[Any], expected_type: str) -> list[Any]:
    """Проверяет и нормализует извлеченные значения к ожидаемому типу.

    Args:
        values: Извлеченные значения.
        expected_type: Ожидаемый тип (`string`, `integer`, `number`, `boolean`, `array`).

    Returns:
        list[Any]: Нормализованный список значений.

    Raises:
        ExtractionError: При несовместимости типов.
    """

    # Пропуск проверки типов для пустого результата извлечения.
    if not values:
        return values

    # Нормализация строковых значений.
    if expected_type == "string":
        return [str(value) for value in values]

    # Нормализация целочисленных значений.
    if expected_type == "integer":
        normalized_integers: list[int] = []
        for value in values:
            try:
                normalized_integers.append(int(value))
            except (TypeError, ValueError) as exc:
                raise ExtractionError(f"Значение `{value}` не приводится к integer.") from exc
        return normalized_integers

    # Нормализация числовых значений.
    if expected_type == "number":
        normalized_numbers: list[float] = []
        for value in values:
            try:
                normalized_numbers.append(float(value))
            except (TypeError, ValueError) as exc:
                raise ExtractionError(f"Значение `{value}` не приводится к number.") from exc
        return normalized_numbers

    # Нормализация булевых значений.
    if expected_type == "boolean":
        normalized_bools: list[bool] = []
        for value in values:
            normalized_bools.append(_parse_bool(value))
        return normalized_bools

    # Для массива возвращаем значения как есть (уже список).
    if expected_type == "array":
        return values

    raise ExtractionError(f"Неподдерживаемый expected_type: {expected_type}")


def _extract_from_node(node: Any, token: str) -> list[Any]:
    """Извлекает значения из текущего узла JSON по одному токену пути.

    Args:
        node: Текущий узел JSON.
        token: Токен пути (например `players[*]`).

    Returns:
        list[Any]: Список найденных значений для данного токена.
    """

    # Спец-токен `*` раскрывает все элементы list или значения dict.
    if token == "*":
        if isinstance(node, list):
            return list(node)
        if isinstance(node, dict):
            return list(node.values())
        return []

    # Разбор токена формата field[*] / field[0].
    indexed_match = TOKEN_WITH_INDEX_PATTERN.match(token)
    if indexed_match:
        # Инициализация имени поля и индекса/звездочки.
        field_name = indexed_match.group("name")
        index_token = indexed_match.group("index")

        # Извлечение массива из dict-узла по имени поля.
        array_value = node.get(field_name) if isinstance(node, dict) else None
        if not isinstance(array_value, list):
            return []

        # Раскрытие всех элементов массива при `[*]`.
        if index_token == "*":
            return list(array_value)

        # Извлечение конкретного индекса массива.
        index = int(index_token)
        if 0 <= index < len(array_value):
            return [array_value[index]]
        return []

    # Токен-число трактуем как индекс списка.
    if token.isdigit():
        index = int(token)
        if isinstance(node, list) and 0 <= index < len(node):
            return [node[index]]
        return []

    # Обычный токен трактуем как ключ dict.
    if isinstance(node, dict) and token in node:
        return [node[token]]

    return []


def _parse_bool(raw_value: Any) -> bool:
    """Преобразует входное значение к bool по понятным правилам.

    Args:
        raw_value: Сырое значение.

    Returns:
        bool: Нормализованное булево значение.

    Raises:
        ExtractionError: При невозможности преобразования к bool.
    """

    # Возврат bool как есть, если тип уже корректный.
    if isinstance(raw_value, bool):
        return raw_value

    normalized = str(raw_value).strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ExtractionError(f"Значение `{raw_value}` не приводится к boolean.")
