"""Utilities for rendering heterogeneous JSON payloads in reusable tabular/object views."""

# Импорт json для красивого отображения вложенных значений в viewer.
import json
# Импорт typing для аннотаций выходных структур viewer-сервиса.
from typing import Any


def build_viewer_context(payload: Any) -> dict[str, Any]:
    """Строит универсальный контекст просмотра JSON для Django templates.

    Args:
        payload: Сырые данные dataset-а (dict/list/scalar).

    Returns:
        dict[str, Any]: Контекст для универсального data viewer шаблона.
    """

    # Определение режима отображения в зависимости от типа корневого JSON.
    mode = _detect_mode(payload)

    # Подготовка контекста для списка объектов (табличный режим).
    if mode == "table":
        columns, rows = _build_table_from_list(payload)
        return {
            "mode": "table",
            "columns": columns,
            "rows": rows,
        }

    # Подготовка контекста для объекта/скаляра (секции + flatten).
    sections = _build_sections(payload)
    flattened = flatten_dot_notation(payload)
    return {
        "mode": "object",
        "sections": sections,
        "flattened": flattened,
    }


def flatten_dot_notation(value: Any, prefix: str = "") -> list[tuple[str, Any]]:
    """Преобразует JSON в плоский список (path, value) в dot-notation.

    Args:
        value: Входной JSON узел.
        prefix: Текущий префикс пути.

    Returns:
        list[tuple[str, Any]]: Плоский список конечных значений с путями.
    """

    # Инициализация результирующего списка flattened значений.
    items: list[tuple[str, Any]] = []

    # Рекурсивная обработка dict-узла.
    if isinstance(value, dict):
        for key, nested_value in value.items():
            nested_prefix = f"{prefix}.{key}" if prefix else str(key)
            items.extend(flatten_dot_notation(nested_value, nested_prefix))
        return items

    # Рекурсивная обработка list-узла.
    if isinstance(value, list):
        for index, nested_value in enumerate(value):
            nested_prefix = f"{prefix}.{index}" if prefix else str(index)
            items.extend(flatten_dot_notation(nested_value, nested_prefix))
        return items

    # Базовый случай: скалярное значение.
    items.append((prefix or "value", value))
    return items


def _detect_mode(payload: Any) -> str:
    """Определяет оптимальный режим viewer для входного payload.

    Args:
        payload: Сырые JSON данные.

    Returns:
        str: `table` для list[dict], иначе `object`.
    """

    # Табличный режим для непустого списка словарей.
    if isinstance(payload, list) and payload and all(isinstance(item, dict) for item in payload):
        return "table"
    # Для остальных структур используем объектный режим.
    return "object"


def _build_table_from_list(payload: list[dict[str, Any]]) -> tuple[list[str], list[dict[str, Any]]]:
    """Строит универсальную таблицу из списка объектов JSON.

    Args:
        payload: Список словарей одинаковой или частично различной структуры.

    Returns:
        tuple[list[str], list[dict[str, Any]]]: Колонки и нормализованные строки.
    """

    # Инициализация полного множества колонок из всех строк списка.
    column_set: set[str] = set()
    for row in payload:
        column_set.update(row.keys())

    # Инициализация стабильного порядка колонок (алфавит для предсказуемости).
    columns = sorted(column_set)

    # Нормализация строк под единую колонночную структуру.
    normalized_rows: list[dict[str, Any]] = []
    for row in payload:
        normalized_row: dict[str, Any] = {}
        for column in columns:
            value = row.get(column)
            normalized_row[column] = _format_cell_value(value)
        normalized_rows.append(normalized_row)

    return columns, normalized_rows


def _build_sections(payload: Any) -> list[dict[str, Any]]:
    """Строит секции для объектного режима viewer.

    Args:
        payload: Входной JSON.

    Returns:
        list[dict[str, Any]]: Секции вида `{title, rows}` для рендера в шаблоне.
    """

    # Инициализация корневого списка секций.
    sections: list[dict[str, Any]] = []

    # Для dict строим отдельную секцию по ключам верхнего уровня.
    if isinstance(payload, dict):
        rows = []
        for key, value in payload.items():
            rows.append({"key": key, "value": _format_cell_value(value)})
        sections.append({"title": "Корневой объект", "rows": rows})
        return sections

    # Для list/scalar выводим единую секцию "Данные".
    sections.append(
        {
            "title": "Данные",
            "rows": [{"key": "value", "value": _format_cell_value(payload)}],
        }
    )
    return sections


def _format_cell_value(value: Any) -> Any:
    """Форматирует значение ячейки для универсального рендера в таблицах.

    Args:
        value: Исходное значение ячейки.

    Returns:
        Any: Отформатированное значение (строка/число/bool/None).
    """

    # Явное отображение пустых значений.
    if value is None:
        return "—"

    # Для dict/list возвращаем JSON строку с сохранением Unicode.
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)

    return value
