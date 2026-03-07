"""Service for persisting query execution payloads as saved datasets."""

# Импорт Any для аннотаций метаданных сохраненного dataset-а.
from typing import Any

# Импорт QueryExecution модели как источника данных для сохранения.
from query_builder.models import QueryExecution
# Импорт SavedDataset модели назначения для хранения результатов.
from saved_data.models import SavedDataset


class SavedDatasetService:
    """Сервис сохранения результатов выполнения запроса в таблицу datasets."""

    def save_from_execution(
        self,
        *,
        execution: QueryExecution,
        name: str,
        description: str = "",
    ) -> SavedDataset:
        """Сохраняет QueryExecution в SavedDataset.

        Args:
            execution: Факт выполнения запроса.
            name: Название набора данных.
            description: Описание набора данных.

        Returns:
            SavedDataset: Созданная запись dataset-а.
        """

        # Определение источника (ручной/автоматический) по типу исполнения.
        source_type = (
            SavedDataset.SOURCE_MANUAL
            if execution.execution_type == QueryExecution.EXECUTION_TYPE_MANUAL
            else SavedDataset.SOURCE_AUTOMATIC
        )

        # Формирование служебных метаданных для будущего анализа dataset-а.
        metadata: dict[str, Any] = {
            "response_status": execution.response_status,
            "response_time_ms": execution.response_time_ms,
            "is_success": execution.is_success,
            "endpoint_path": execution.request_path,
            "endpoint_method": execution.request_method,
        }

        # Создание записи сохраненного dataset-а.
        dataset = SavedDataset.objects.create(
            name=name,
            description=description,
            execution=execution,
            source_type=source_type,
            query_text=execution.final_url,
            raw_payload=execution.response_body or {},
            metadata=metadata,
        )
        return dataset
