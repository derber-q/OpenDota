"""Presentation helpers for human-friendly parameter descriptions in query builder UI."""

# Импорт re для нормализации текста описаний параметров в одну строку.
import re
# Импорт Iterable для типизации коллекций параметров при пакетной обработке.
from typing import Iterable

# Импорт endpoint и parameter моделей для строгой типизации сервисных функций.
from opendota_api.models import ApiEndpointMetadata, ApiParameterMetadata

# Инициализация каталога RU-описаний параметров по общему имени параметра OpenDota.
PARAMETER_DESCRIPTIONS_RU = {
    "account_id": "ID аккаунта игрока в формате Steam32.",
    "against_hero_id": "ID героев соперника; можно указать несколько значений.",
    "date": "Период в днях назад от текущего момента.",
    "excluded_account_id": "ID игроков, которых нужно исключить из выборки.",
    "field": "Название метрики, по которой строится выборка.",
    "game_mode": "ID игрового режима Dota 2.",
    "having": "Минимальное число матчей для включения записи в результат.",
    "hero_id": "ID героя Dota 2.",
    "included_account_id": "ID игроков, которые обязательно должны присутствовать в матче.",
    "is_radiant": "Фильтр по стороне игрока: Radiant или Dire.",
    "item": "Системное имя предмета для фильтрации (например `spirit_vessel`).",
    "jobId": "ID задачи парсинга, полученный при запросе обработки матча.",
    "lane_role": "Роль/линия игрока (safe, mid, offlane, jungle).",
    "league_id": "ID лиги или турнира.",
    "less_than_match_id": "Вернуть матчи с ID меньше указанного значения (пагинация по ID).",
    "limit": "Максимальное количество записей в ответе.",
    "lobby_type": "ID типа лобби (ranked, normal и т.д.).",
    "match_id": "ID матча Dota 2.",
    "max_rank": "Верхняя граница рейтингового диапазона игроков.",
    "min_rank": "Нижняя граница рейтингового диапазона игроков.",
    "offset": "Смещение от начала выборки (для пагинации).",
    "page": "Номер страницы результата (нумерация с 0).",
    "patch": "ID патча Dota 2.",
    "project": "Список полей, которые нужно вернуть в ответе.",
    "q": "Строка поиска по имени игрока.",
    "region": "ID региона игрового сервера.",
    "resource": "Название справочного ресурса (`heroes`, `items`, `abilities` и т.д.).",
    "scenario": "Название сценария для сценарной статистики.",
    "significant": "Учитывать только значимые/стандартные матчи.",
    "sort": "Поле, по которому нужно отсортировать результат.",
    "sql": "SQL-запрос для OpenDota Explorer (URL-encoded строка).",
    "teamA": "Список героев первой команды для поиска матчей.",
    "teamB": "Список героев второй команды для поиска матчей.",
    "team_id": "ID профессиональной команды.",
    "turbo": "Учитывать ли turbo-матчи.",
    "win": "Фильтр по исходу: победа или поражение.",
    "with_hero_id": "ID героев в команде игрока; можно указать несколько значений.",
}

# Инициализация operation-specific каталога описаний для неоднозначных параметров.
OPERATION_PARAMETER_DESCRIPTIONS_RU = {
    ("get_players_by_account_id_histograms_by_field", "field"): (
        "Показатель игрока, для которого нужно построить гистограмму распределения."
    ),
    ("get_records_by_field", "field"): "Название метрики, по которой нужно показать рекорды.",
}


def get_parameter_short_description(*, endpoint: ApiEndpointMetadata, parameter: ApiParameterMetadata) -> str:
    """Возвращает человеко-понятное описание параметра для UI конструктора.

    Args:
        endpoint: Endpoint метаданных OpenDota, к которому относится параметр.
        parameter: Метаданные параметра endpoint-а.

    Returns:
        str: Краткое описание параметра на русском языке.
    """

    # Нормализация description_ru из metadata с приоритетом для уже локализованных текстов.
    localized_description = _normalize_single_line(parameter.description_ru)
    if localized_description and _contains_cyrillic(localized_description):
        return localized_description

    # Поиск operation-specific описания для неоднозначных параметров.
    operation_key = (endpoint.operation_id, parameter.name)
    operation_description = OPERATION_PARAMETER_DESCRIPTIONS_RU.get(operation_key, "")
    if operation_description:
        return operation_description

    # Поиск описания по общему имени параметра из curated-каталога.
    parameter_description = PARAMETER_DESCRIPTIONS_RU.get(parameter.name, "")
    if parameter_description:
        return parameter_description

    # Возврат fallback на основе исходных metadata полей, если параметр новый.
    source_candidates = [parameter.description, parameter.description_ru]
    for source_text in source_candidates:
        # Нормализация исходного текста параметра в однострочный формат.
        normalized_text = _normalize_single_line(source_text)
        if normalized_text:
            return f"Параметр OpenDota: {normalized_text}"

    # Возврат безопасного fallback, если у параметра отсутствуют описания.
    return f"Параметр `{parameter.name}` в запросе OpenDota."


def attach_parameter_ui_descriptions(
    *,
    endpoint: ApiEndpointMetadata,
    parameters: Iterable[ApiParameterMetadata],
) -> list[ApiParameterMetadata]:
    """Добавляет к параметрам поле `ui_description_ru` для рендера в шаблонах.

    Args:
        endpoint: Endpoint, для которого строится UI параметров.
        parameters: Коллекция параметров endpoint-а.

    Returns:
        list[ApiParameterMetadata]: Тот же список параметров с заполненным `ui_description_ru`.
    """

    # Инициализация materialized списка параметров для безопасного повторного обхода.
    prepared_parameters = list(parameters)
    for parameter in prepared_parameters:
        # Инициализация итогового описания параметра для UI.
        ui_description_ru = get_parameter_short_description(endpoint=endpoint, parameter=parameter)
        # Динамическое поле используется только в presentation-слое template rendering.
        parameter.ui_description_ru = ui_description_ru
    return prepared_parameters


def _normalize_single_line(value: str | None) -> str:
    """Нормализует произвольный текст в компактную однострочную форму.

    Args:
        value: Исходный текст описания.

    Returns:
        str: Нормализованная строка без лишних пробелов и переносов.
    """

    # Инициализация fallback пустой строки для nullable значений.
    raw_value = value or ""
    # Нормализация пробелов и переводов строки в единый пробел.
    normalized_value = re.sub(r"\s+", " ", raw_value).strip()
    return normalized_value


def _contains_cyrillic(value: str) -> bool:
    """Проверяет наличие кириллических символов в тексте.

    Args:
        value: Текст для проверки.

    Returns:
        bool: True, если строка содержит кириллицу.
    """

    # Проверка на наличие русских букв в строке описания.
    return bool(re.search(r"[А-Яа-яЁё]", value))
