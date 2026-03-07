"""Presentation helpers for endpoint labels and descriptions in query builder UI."""

# Импорт re для нормализации пробелов в многострочных описаниях endpoint-ов.
import re

# Импорт модели endpoint-а для строгой типизации функций представления.
from opendota_api.models import ApiEndpointMetadata

# Инициализация каталога русских описаний endpoint-ов по operation_id OpenDota OpenAPI.
OPERATION_DESCRIPTIONS_RU = {
    "get_matches_by_match_id": "Подробная статистика конкретного матча: команды, игроки, события и ключевые показатели.",
    "get_players_by_account_id": "Профиль игрока и общая сводная информация по аккаунту.",
    "get_players_by_account_id_select_wl": "Количество побед и поражений игрока по выбранным фильтрам.",
    "get_players_by_account_id_select_recent_matches": "Последние сыгранные матчи игрока.",
    "get_players_by_account_id_select_matches": "История матчей игрока с возможностью фильтрации.",
    "get_players_by_account_id_select_heroes": "Статистика игрока по отдельным героям.",
    "get_players_by_account_id_select_peers": "Игроки, с которыми этот аккаунт чаще всего играл вместе.",
    "get_players_by_account_id_select_pros": "Профессиональные игроки, встречавшиеся в матчах с этим аккаунтом.",
    "get_players_by_account_id_select_totals": "Суммарные показатели игрока по ключевым метрикам.",
    "get_players_by_account_id_select_counts": "Счетчики различных игровых событий для игрока.",
    "get_players_by_account_id_histograms_by_field": "Распределение выбранного показателя игрока по диапазонам значений.",
    "get_players_by_account_id_select_wardmap": "Карта установок вардов игроком по зонам карты.",
    "get_players_by_account_id_select_wordcloud": "Часто используемые слова из игрового чата игрока.",
    "get_players_by_account_id_select_ratings": "История изменений рейтинга (MMR) игрока.",
    "get_players_by_account_id_select_rankings": "Позиции игрока в рейтингах по героям.",
    "post_refresh": "Запуск обновления и повторного парсинга данных игрока.",
    "get_top_players": "Топ игроков по выбранному герою и роли.",
    "get_pro_players": "Список профессиональных игроков и их основные данные.",
    "get_pro_matches": "Лента профессиональных матчей.",
    "get_public_matches": "Лента публичных матчей из матчмейкинга.",
    "get_parsed_matches": "Матчи, которые недавно были распарсены OpenDota.",
    "get_explorer": "Выполнение SQL-запроса в OpenDota Explorer и получение результата.",
    "get_metadata": "Служебные метаданные OpenDota: версии, обновления и состояние данных.",
    "get_distributions": "Глобальные распределения игровых метрик по матчам.",
    "get_search": "Поиск игроков по имени или никнейму.",
    "get_rankings": "Глобальные рейтинги игроков по героям.",
    "get_benchmarks": "Эталонные метрики героя (перцентили) для сравнения матчей.",
    "get_health": "Проверка доступности и состояния API OpenDota.",
    "get_request_by_job_id": "Статус задания на парсинг матча по идентификатору задачи.",
    "post_request_by_job_id": "Постановка матча в очередь на парсинг по ID матча.",
    "get_find_matches": "Поиск матчей по расширенным фильтрам (герой, игрок, лига и др.).",
    "get_heroes": "Справочник всех героев Dota 2.",
    "get_hero_stats": "Сводная статистика по каждому герою.",
    "get_heroes_by_hero_id_select_matches": "Матчи выбранного героя с доступными фильтрами.",
    "get_heroes_by_hero_id_select_matchups": "Статистика матчапов выбранного героя против других героев.",
    "get_heroes_by_hero_id_select_durations": "Распределение результатов героя по длительности матчей.",
    "get_heroes_by_hero_id_select_players": "Игроки с лучшими результатами на выбранном герое.",
    "get_heroes_by_hero_id_select_item_popularity": "Популярность и винрейт предметов для выбранного героя.",
    "get_leagues": "Список лиг и турниров.",
    "get_leagues_by_league_id": "Информация о конкретной лиге или турнире.",
    "get_leagues_by_league_id_select_matches": "Матчи выбранной лиги.",
    "get_leagues_by_league_id_select_match_ids": "Идентификаторы матчей выбранной лиги.",
    "get_leagues_by_league_id_select_teams": "Команды, участвующие в выбранной лиге.",
    "get_teams": "Список профессиональных команд.",
    "get_teams_by_team_id": "Профиль команды и базовая информация.",
    "get_teams_by_team_id_select_matches": "Матчи выбранной команды.",
    "get_teams_by_team_id_select_players": "Игроки текущего состава выбранной команды.",
    "get_teams_by_team_id_select_heroes": "Герои, которых чаще всего использует выбранная команда.",
    "get_records_by_field": "Рекорды по выбранной игровой метрике.",
    "get_live": "Текущие live-матчи и оперативные данные по ним.",
    "get_scenarios_item_timings": "Сценарии по таймингам покупки ключевых предметов.",
    "get_scenarios_lane_roles": "Сценарии по ролям и линиям (lane roles).",
    "get_scenarios_misc": "Прочие сценарные статистики OpenDota.",
    "get_schema": "JSON-схемы данных OpenDota для таблиц и сущностей.",
    "get_constants_by_resource": "Справочные константы Dota 2: предметы, способности, патчи и другие ресурсы.",
}

# Инициализация справочника fallback-описаний по path, если operation_id не найден.
KNOWN_PATH_DESCRIPTIONS_RU = [
    ("/players/", "Данные и статистика по выбранному игроку."),
    ("/matches/", "Данные и статистика по выбранному матчу."),
    ("/heroes", "Справочные данные и статистика по героям."),
    ("/teams", "Данные о командах и их матчах."),
    ("/leagues", "Данные о лигах и турнирных матчах."),
    ("/scenarios", "Сценарные аналитические выборки OpenDota."),
    ("/constants", "Справочные игровые константы Dota 2."),
]


def get_endpoint_short_description(endpoint: ApiEndpointMetadata) -> str:
    """Возвращает краткое описание endpoint-а для отображения в UI.

    Args:
        endpoint: Объект metadata выбранного endpoint-а OpenDota.

    Returns:
        str: Короткое описание endpoint-а в одну строку.
    """

    # Нормализация поля description_ru из metadata (приоритет для реально локализованных текстов).
    localized_description = _normalize_single_line(endpoint.description_ru)
    if localized_description and _contains_cyrillic(localized_description):
        return localized_description

    # Поиск человеко-понятного описания по operation_id из каталога OpenDota endpoint-ов.
    operation_description = OPERATION_DESCRIPTIONS_RU.get(endpoint.operation_id, "")
    if operation_description:
        return operation_description

    # Поиск fallback-описания по path endpoint-а.
    known_description = _find_known_path_description(path=endpoint.path)
    if known_description:
        return known_description

    # Нормализация fallback текста из summary/description, если не найдено готовое описание.
    source_candidates = [endpoint.summary, endpoint.description, localized_description]
    for raw_text in source_candidates:
        normalized_text = _normalize_single_line(raw_text)
        if normalized_text:
            # Возврат русской обертки для нелокализованного текста OpenDota.
            return f"Описание endpoint-а OpenDota: {normalized_text}"
    # Возврат безопасного fallback текста, если описание отсутствует в metadata.
    return "Краткое описание endpoint-а пока отсутствует в metadata OpenDota."


def build_endpoint_choice_label(endpoint: ApiEndpointMetadata, *, max_length: int = 120) -> str:
    """Формирует человекочитаемый label endpoint-а для выпадающего списка.

    Args:
        endpoint: Объект metadata endpoint-а.
        max_length: Максимальная длина итогового текста описания в option.

    Returns:
        str: Строка формата `METHOD PATH — Описание`.
    """

    # Инициализация сигнатуры endpoint-а для быстрой идентификации в списке.
    endpoint_signature = f"{endpoint.method} {endpoint.path}"
    # Инициализация краткого описания endpoint-а для подсказки в dropdown.
    short_description = get_endpoint_short_description(endpoint=endpoint)
    # Нормализация длины описания, чтобы не ломать layout длинными текстами.
    truncated_description = _truncate_text(text=short_description, max_length=max_length)
    # Возврат итогового label для отображения в select.
    return f"{endpoint_signature} — {truncated_description}"


def _normalize_single_line(value: str | None) -> str:
    """Нормализует описание endpoint-а в компактную строку без лишних пробелов.

    Args:
        value: Исходный текст описания из metadata.

    Returns:
        str: Очищенный текст одной строкой или пустая строка.
    """

    # Инициализация fallback пустой строки для nullable значений.
    raw_value = value or ""
    # Нормализация пробелов и переносов в единый разделитель.
    normalized_value = re.sub(r"\s+", " ", raw_value).strip()
    return normalized_value


def _contains_cyrillic(value: str) -> bool:
    """Проверяет наличие кириллических символов в тексте описания.

    Args:
        value: Текст описания endpoint-а.

    Returns:
        bool: True, если в строке есть хотя бы один кириллический символ.
    """

    # Проверка текста на наличие букв кириллицы.
    return bool(re.search(r"[А-Яа-яЁё]", value))


def _find_known_path_description(*, path: str) -> str:
    """Возвращает короткое RU описание endpoint-а по известному path-префиксу.

    Args:
        path: Путь endpoint-а OpenDota из metadata.

    Returns:
        str: Подготовленное описание или пустая строка.
    """

    # Нормализация path для устойчивого сопоставления с префиксами.
    normalized_path = _normalize_single_line(path).lower()
    for known_prefix, description_ru in KNOWN_PATH_DESCRIPTIONS_RU:
        if normalized_path.startswith(known_prefix.lower()):
            return description_ru
    return ""


def _truncate_text(*, text: str, max_length: int) -> str:
    """Обрезает длинный текст до ограниченной длины с многоточием.

    Args:
        text: Исходный текст описания.
        max_length: Допустимая максимальная длина результата.

    Returns:
        str: Обрезанный текст без разрыва середины слова, если возможно.
    """

    # Возврат исходного текста, если ограничение длины не нарушено.
    if len(text) <= max_length:
        return text
    # Инициализация доступной длины с учетом символа многоточия.
    threshold = max(1, max_length - 1)
    # Инициализация промежуточного текста до порога длины.
    clipped = text[:threshold].rstrip()
    # Инициализация позиции последнего пробела для аккуратного обрезания по слову.
    last_space_position = clipped.rfind(" ")
    if last_space_position > max_length // 2:
        clipped = clipped[:last_space_position]
    # Возврат текста с суффиксом многоточия.
    return f"{clipped}…"
