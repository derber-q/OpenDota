"""Shared pytest fixtures for OpenDota Manager test suite."""

# Импорт json для загрузки fixture схемы OpenAPI из файла.
import json
# Импорт pathlib для безопасной работы с путями fixture файлов.
from pathlib import Path

# Импорт pytest для объявления общих fixtures.
import pytest


@pytest.fixture
def openapi_sample_schema():
    """Возвращает sample OpenAPI схему для тестов синхронизации metadata.

    Returns:
        dict: JSON-структура схемы OpenAPI.
    """

    # Инициализация абсолютного пути до sample fixture файла.
    fixture_path = Path(__file__).resolve().parent / "fixtures" / "opendota_openapi_sample.json"
    # Загрузка JSON fixture в dict.
    return json.loads(fixture_path.read_text(encoding="utf-8"))
