"""Tests for saved dataset service logic."""

# Импорт pytest для django db mark.
import pytest

# Импорт QueryExecution модели для констант execution types.
from query_builder.models import QueryExecution
# Импорт сервиса сохранения dataset-ов.
from saved_data.services.dataset_service import SavedDatasetService

# Импорт фабрики execution модели.
from tests.factories import QueryExecutionFactory


@pytest.mark.django_db
def test_save_from_execution_creates_manual_dataset():
    """Проверяет сохранение ручного исполнения в SavedDataset."""

    # Подготовка успешного ручного исполнения запроса.
    execution = QueryExecutionFactory(execution_type=QueryExecution.EXECUTION_TYPE_MANUAL, is_success=True)

    # Сохранение dataset-а через сервис.
    dataset = SavedDatasetService().save_from_execution(
        execution=execution,
        name="Ручной результат",
        description="Описание",
    )

    assert dataset.source_type == "manual"
    assert dataset.execution_id == execution.id
    assert dataset.query_text == execution.final_url


@pytest.mark.django_db
def test_save_from_execution_creates_automatic_dataset():
    """Проверяет сохранение автоматического исполнения в SavedDataset."""

    # Подготовка успешного автоматического исполнения запроса.
    execution = QueryExecutionFactory(execution_type=QueryExecution.EXECUTION_TYPE_AUTOMATIC, is_success=True)

    # Сохранение dataset-а через сервис.
    dataset = SavedDatasetService().save_from_execution(
        execution=execution,
        name="Авто результат",
        description="Описание",
    )

    assert dataset.source_type == "automatic"
    assert dataset.execution_id == execution.id
