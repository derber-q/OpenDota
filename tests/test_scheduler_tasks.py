"""Tests for scheduler service and Celery tasks of scheduled queries."""

# Импорт timedelta для подготовки due next_run_at значений.
from datetime import timedelta

# Импорт timezone для создания timezone-aware времени в тестах.
from django.utils import timezone

# Импорт pytest для db mark и monkeypatch.
import pytest

# Импорт модели выполнения запроса для констант execution_type.
from query_builder.models import QueryExecution
# Импорт celery tasks scheduled_queries.
from scheduled_queries import tasks as scheduled_tasks
# Импорт модель лога исполнений расписаний.
from scheduled_queries.models import ScheduledQueryExecutionLog
# Импорт сервис резерва due расписаний.
from scheduled_queries.services.scheduler import SchedulerService

# Импорт фабрик расписаний и execution записей.
from tests.factories import QueryExecutionFactory, ScheduledQueryFactory


@pytest.mark.django_db
def test_scheduler_reserve_due_queries_moves_next_run_and_creates_log():
    """Проверяет резервирование due задач и создание idempotent execution log."""

    # Подготовка due расписания, которое нужно зарезервировать прямо сейчас.
    scheduled_query = ScheduledQueryFactory(next_run_at=timezone.now() - timedelta(minutes=1), is_active=True)

    # Резервирование due расписаний сервисом планировщика.
    reserved = SchedulerService().reserve_due_queries(limit=10)

    assert len(reserved) == 1
    reserved_query, planned_for = reserved[0]
    assert reserved_query.id == scheduled_query.id

    # Проверка создания execution log на конкретное planned_for.
    assert ScheduledQueryExecutionLog.objects.filter(scheduled_query=scheduled_query, planned_for=planned_for).exists()

    # Проверка, что next_run_at был сдвинут вперед после резерва.
    scheduled_query.refresh_from_db()
    assert scheduled_query.next_run_at > planned_for


@pytest.mark.django_db
def test_dispatch_due_scheduled_queries_enqueues_run_tasks(monkeypatch):
    """Проверяет, что dispatch отправляет due задачи в очередь run task."""

    # Подготовка due расписания для dispatch.
    ScheduledQueryFactory(next_run_at=timezone.now() - timedelta(minutes=1), is_active=True)

    # Инициализация списка для фиксации вызовов delay().
    enqueued_calls = []

    # Подмена Celery delay на запись аргументов в список.
    monkeypatch.setattr(
        scheduled_tasks.run_scheduled_query,
        "delay",
        lambda scheduled_query_id, planned_for_iso: enqueued_calls.append((scheduled_query_id, planned_for_iso)),
    )

    # Запуск dispatch задачи.
    dispatched_count = scheduled_tasks.dispatch_due_scheduled_queries()

    assert dispatched_count == 1
    assert len(enqueued_calls) == 1


@pytest.mark.django_db
def test_run_scheduled_query_success_creates_dataset_and_updates_log(monkeypatch):
    """Проверяет успешный run_scheduled_query сценарий без реального HTTP запроса."""

    # Подготовка расписания и reserved execution log на planned_for.
    scheduled_query = ScheduledQueryFactory(next_run_at=timezone.now() + timedelta(minutes=5), is_active=True)
    planned_for = timezone.now()
    ScheduledQueryExecutionLog.objects.create(
        scheduled_query=scheduled_query,
        planned_for=planned_for,
        status=ScheduledQueryExecutionLog.STATUS_SKIPPED,
    )

    # Подготовка fake execution результата успешного авто-запроса.
    fake_execution = QueryExecutionFactory(
        endpoint=scheduled_query.endpoint,
        execution_type=QueryExecution.EXECUTION_TYPE_AUTOMATIC,
        is_success=True,
        error_message="",
    )

    # Подмена QueryExecutionService.execute на возврат fake execution.
    monkeypatch.setattr(
        scheduled_tasks.QueryExecutionService,
        "execute",
        lambda self, **kwargs: fake_execution,
    )

    # Инициализация флага вызова сохранения dataset-а.
    save_calls = []

    # Подмена SavedDatasetService.save_from_execution для фиксации факта вызова.
    monkeypatch.setattr(
        scheduled_tasks.SavedDatasetService,
        "save_from_execution",
        lambda self, **kwargs: save_calls.append(kwargs),
    )

    # Запуск задачи выполнения расписания.
    status = scheduled_tasks.run_scheduled_query(scheduled_query.id, planned_for.isoformat())

    assert status == "success"
    assert len(save_calls) == 1

    # Проверка обновления статуса execution log на success.
    execution_log = ScheduledQueryExecutionLog.objects.get(scheduled_query=scheduled_query, planned_for=planned_for)
    assert execution_log.status == ScheduledQueryExecutionLog.STATUS_SUCCESS
    assert execution_log.query_execution_id == fake_execution.id
