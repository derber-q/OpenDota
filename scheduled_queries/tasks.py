"""Celery tasks for dispatching and executing scheduled OpenDota queries."""

# Импорт logging для логов фоновых задач Celery.
import logging
# Импорт datetime для парсинга planned_for аргумента задачи.
from datetime import datetime

# Импорт shared_task для объявления фоновых задач Celery.
from celery import shared_task
# Импорт timezone для timestamp полей запуска.
from django.utils import timezone

# Импорт QueryExecution модели для выбора execution_type констант.
from query_builder.models import QueryExecution
# Импорт сервиса выполнения validated запроса.
from query_builder.services.query_execution import QueryExecutionService
# Импорт ValidatedQuery DTO и валидатора ручного URL.
from query_builder.services.query_validation import QueryValidationService, ValidatedQuery
# Импорт сервиса сохранения dataset-ов из execution результатов.
from saved_data.services.dataset_service import SavedDatasetService
# Импорт ScheduledQuery и логов планировщика.
from scheduled_queries.models import ScheduledQuery, ScheduledQueryExecutionLog
# Импорт сервиса резерва due задач и обновления execution логов.
from scheduled_queries.services.scheduler import SchedulerService

# Инициализация логгера модуля Celery задач расписаний.
logger = logging.getLogger(__name__)


@shared_task(name="scheduled_queries.tasks.dispatch_due_scheduled_queries")
def dispatch_due_scheduled_queries() -> int:
    """Находит due расписания и отправляет каждое на асинхронное выполнение.

    Returns:
        int: Количество зарезервированных задач запуска.
    """

    # Инициализация сервиса планировщика для безопасного резерва due задач.
    scheduler_service = SchedulerService()
    # Резервирование due расписаний с фиксацией planned_for.
    reserved = scheduler_service.reserve_due_queries(limit=50)

    # Отправка каждой зарезервированной задачи в отдельную Celery job.
    for scheduled_query, planned_for in reserved:
        run_scheduled_query.delay(scheduled_query.id, planned_for.isoformat())

    # Возврат количества отправленных в очередь задач.
    return len(reserved)


@shared_task(name="scheduled_queries.tasks.run_scheduled_query")
def run_scheduled_query(scheduled_query_id: int, planned_for_iso: str) -> str:
    """Выполняет один автоматический запрос по указанному расписанию.

    Args:
        scheduled_query_id: ID ScheduledQuery записи.
        planned_for_iso: Плановое время запуска в ISO формате.

    Returns:
        str: Итоговый статус выполнения (`success`/`failed`).
    """

    # Инициализация сервисов выполнения/валидации/логирования.
    scheduler_service = SchedulerService()
    execution_service = QueryExecutionService()
    validation_service = QueryValidationService()
    dataset_service = SavedDatasetService()

    # Парсинг planned_for времени из task аргумента.
    planned_for = datetime.fromisoformat(planned_for_iso)

    # Загрузка расписания из БД по идентификатору.
    scheduled_query = ScheduledQuery.objects.get(id=scheduled_query_id)
    # Отметка старта выполнения в журнале ScheduledQueryExecutionLog.
    execution_log = scheduler_service.mark_log_started(
        scheduled_query=scheduled_query,
        planned_for=planned_for,
    )

    try:
        # Построение validated query в зависимости от source_type расписания.
        if scheduled_query.source_type == ScheduledQuery.SOURCE_TEMPLATE and scheduled_query.query_template:
            template = scheduled_query.query_template
            validated_query = ValidatedQuery(
                endpoint=template.endpoint,
                path_params=template.path_params,
                query_params=template.query_params,
                preview_url=template.preview_url,
            )
        else:
            validated_query = validation_service.validate_from_manual_url(
                manual_url=scheduled_query.manual_query_url,
            )

        # Фактическое выполнение запроса через общий execution-сервис.
        query_execution = execution_service.execute(
            validated_query=validated_query,
            execution_type=QueryExecution.EXECUTION_TYPE_AUTOMATIC,
            query_template=scheduled_query.query_template,
            scheduled_query=scheduled_query,
        )

        # Обновление последнего запуска расписания.
        scheduled_query.last_run_at = timezone.now()

        # Обработка успешного/ошибочного результата выполнения.
        if query_execution.is_success:
            # Сброс текста последней ошибки при успешном запуске.
            scheduled_query.last_error = ""
            # Сохранение успешного auto execution в общий реестр dataset-ов.
            dataset_name = f"{scheduled_query.name} [{planned_for:%Y-%m-%d %H:%M}]"
            dataset_description = (
                f"Автоматический запуск регулярного запроса `{scheduled_query.name}`. "
                f"Плановое время: {planned_for:%Y-%m-%d %H:%M}."
            )
            dataset_service.save_from_execution(
                execution=query_execution,
                name=dataset_name,
                description=dataset_description,
            )
            # Фиксация успешного статуса лога.
            scheduler_service.mark_log_finished(
                execution_log=execution_log,
                status=ScheduledQueryExecutionLog.STATUS_SUCCESS,
                error_message="",
                query_execution=query_execution,
            )
            status = "success"
        else:
            # Фиксация текста ошибки при неуспешном HTTP/transport результате.
            scheduled_query.last_error = query_execution.error_message
            scheduler_service.mark_log_finished(
                execution_log=execution_log,
                status=ScheduledQueryExecutionLog.STATUS_FAILED,
                error_message=query_execution.error_message,
                query_execution=query_execution,
            )
            status = "failed"

        # Сохранение обновленных полей расписания.
        scheduled_query.save(update_fields=["last_run_at", "last_error", "updated_at"])
        return status

    except Exception as exc:  # pylint: disable=broad-exception-caught
        # Логирование неожиданной ошибки выполнения авто-запроса.
        logger.exception("Scheduled query failed: id=%s", scheduled_query_id)
        # Сохранение последней ошибки и времени запуска в расписании.
        scheduled_query.last_run_at = timezone.now()
        scheduled_query.last_error = str(exc)
        scheduled_query.save(update_fields=["last_run_at", "last_error", "updated_at"])
        # Фиксация failed статуса в execution журнале.
        scheduler_service.mark_log_finished(
            execution_log=execution_log,
            status=ScheduledQueryExecutionLog.STATUS_FAILED,
            error_message=str(exc),
            query_execution=None,
        )
        return "failed"
