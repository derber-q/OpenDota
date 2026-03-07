"""Service for executing validated OpenDota queries and persisting execution facts."""

# Импорт logging для журналирования ошибок исполнения запросов.
import logging

# Импорт transaction для атомарного сохранения факта выполнения запроса.
from django.db import transaction

# Импорт OpenDota HTTP клиента и доменного исключения.
from opendota_api.services.client import OpenDotaClientError, OpenDotaHttpClient
# Импорт ValidatedQuery результата из сервиса валидации query builder.
from query_builder.services.query_validation import ValidatedQuery

# Импорт модели исполнения запроса для записи факта запуска.
from query_builder.models import QueryExecution, QueryTemplate

# Инициализация module-level логгера.
logger = logging.getLogger(__name__)


class QueryExecutionService:
    """Сервис выполнения OpenDota запросов и сохранения `QueryExecution`."""

    def __init__(self):
        """Инициализирует HTTP-клиент OpenDota для повторного использования."""

        # Инициализация HTTP клиента с retry/timeout политикой.
        self.client = OpenDotaHttpClient()

    def execute(
        self,
        *,
        validated_query: ValidatedQuery,
        execution_type: str,
        query_template: QueryTemplate | None = None,
        scheduled_query=None,
    ) -> QueryExecution:
        """Выполняет validated query и сохраняет результат как `QueryExecution`.

        Args:
            validated_query: Провалидированный запрос.
            execution_type: Тип запуска (manual/automatic).
            query_template: Опциональный шаблон-источник.
            scheduled_query: Опциональная ссылка на ScheduledQuery.

        Returns:
            QueryExecution: Запись факта выполнения запроса.
        """

        # Инициализация соответствия execution_type к run_type usage-лога.
        run_type = "manual" if execution_type == QueryExecution.EXECUTION_TYPE_MANUAL else "automatic"

        try:
            # Выполнение HTTP запроса к OpenDota API через безопасный клиент.
            response_payload = self.client.request(
                path=validated_query.endpoint.path,
                method=validated_query.endpoint.method,
                path_params=validated_query.path_params,
                query_params=validated_query.query_params,
                endpoint=validated_query.endpoint,
                run_type=run_type,
            )

            # Транзакционное создание успешного факта выполнения запроса.
            with transaction.atomic():
                execution = QueryExecution.objects.create(
                    endpoint=validated_query.endpoint,
                    execution_type=execution_type,
                    query_template=query_template,
                    scheduled_query=scheduled_query,
                    request_method=validated_query.endpoint.method,
                    request_path=validated_query.endpoint.path,
                    final_url=response_payload["url"],
                    path_params=validated_query.path_params,
                    query_params=validated_query.query_params,
                    response_status=response_payload["status_code"],
                    response_time_ms=response_payload["duration_ms"],
                    is_success=True,
                    error_message="",
                    response_body=response_payload["data"],
                    response_headers=response_payload["headers"],
                )
            return execution

        except OpenDotaClientError as exc:
            # Логирование ошибки запроса к OpenDota API для диагностики.
            logger.warning("OpenDota execution failed: %s", exc)

            # Создание неуспешной записи исполнения запроса.
            with transaction.atomic():
                execution = QueryExecution.objects.create(
                    endpoint=validated_query.endpoint,
                    execution_type=execution_type,
                    query_template=query_template,
                    scheduled_query=scheduled_query,
                    request_method=validated_query.endpoint.method,
                    request_path=validated_query.endpoint.path,
                    final_url=validated_query.preview_url,
                    path_params=validated_query.path_params,
                    query_params=validated_query.query_params,
                    response_status=None,
                    response_time_ms=0,
                    is_success=False,
                    error_message=str(exc),
                    response_body=None,
                    response_headers={},
                )
            return execution
