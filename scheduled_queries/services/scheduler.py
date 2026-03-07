"""Scheduling services for selecting due queries and logging executions safely."""

# Импорт logging для диагностики фоновых запусков расписаний.
import logging
# Импорт datetime для typed параметров planned_for.
from datetime import datetime

# Импорт transaction для блокировок и атомарности конкурентных запусков.
from django.db import transaction
# Импорт timezone для работы с timezone-aware временем запуска.
from django.utils import timezone

# Импорт ScheduledQuery и ScheduledQueryExecutionLog моделей расписаний.
from scheduled_queries.models import ScheduledQuery, ScheduledQueryExecutionLog

# Инициализация module logger для сервиса планировщика.
logger = logging.getLogger(__name__)


class SchedulerService:
    """Сервис подбора due-заданий и фиксации плановых запусков."""

    def reserve_due_queries(self, *, now: datetime | None = None, limit: int = 20) -> list[tuple[ScheduledQuery, datetime]]:
        """Резервирует due-расписания для запуска и сдвигает `next_run_at`.

        Args:
            now: Опорное время проверки due задач.
            limit: Максимальное число задач за один проход dispatch.

        Returns:
            list[tuple[ScheduledQuery, datetime]]: Пары (scheduled_query, planned_for).
        """

        # Инициализация текущего времени планировщика.
        current_time = now or timezone.now()
        # Инициализация списка зарезервированных запусков.
        reserved: list[tuple[ScheduledQuery, datetime]] = []

        # Транзакция с row-level lock для защиты от дублей между несколькими воркерами.
        with transaction.atomic():
            # Выбор due и активных расписаний с блокировкой строк.
            due_queries = (
                ScheduledQuery.objects.select_for_update(skip_locked=True)
                .filter(is_active=True, next_run_at__isnull=False, next_run_at__lte=current_time)
                .order_by("next_run_at")[:limit]
            )

            for scheduled_query in due_queries:
                # Фиксация планового времени запуска до его обновления.
                planned_for = scheduled_query.next_run_at

                # Защита от дублей логов запуска при повторном dispatch.
                execution_log, created = ScheduledQueryExecutionLog.objects.get_or_create(
                    scheduled_query=scheduled_query,
                    planned_for=planned_for,
                    defaults={
                        "status": ScheduledQueryExecutionLog.STATUS_SKIPPED,
                    },
                )
                if not created:
                    # Пропуск, если лог на этот planned_for уже создан ранее.
                    logger.info(
                        "Skip duplicate scheduled reservation: query=%s planned_for=%s",
                        scheduled_query.id,
                        planned_for,
                    )
                    continue

                # Обновление времени следующего запуска сразу после резерва.
                scheduled_query.next_run_at = scheduled_query.calculate_next_run(reference_time=planned_for)
                scheduled_query.save(update_fields=["next_run_at", "updated_at"])

                # Добавление задачи в список для асинхронного выполнения.
                reserved.append((scheduled_query, planned_for))

                # Промежуточное обновление статуса лога после резерва.
                execution_log.status = ScheduledQueryExecutionLog.STATUS_SKIPPED
                execution_log.save(update_fields=["status", "updated_at"])

        return reserved

    def mark_log_started(self, *, scheduled_query: ScheduledQuery, planned_for: datetime) -> ScheduledQueryExecutionLog:
        """Отмечает начало выполнения запланированного auto-запроса.

        Args:
            scheduled_query: Расписание, которое сейчас исполняется.
            planned_for: Плановое время запуска.

        Returns:
            ScheduledQueryExecutionLog: Запись журнала запуска.
        """

        # Инициализация и загрузка записи лога для planned_for.
        execution_log = ScheduledQueryExecutionLog.objects.get(
            scheduled_query=scheduled_query,
            planned_for=planned_for,
        )
        # Установка фактического старта и предварительного статуса.
        execution_log.started_at = timezone.now()
        execution_log.status = ScheduledQueryExecutionLog.STATUS_SKIPPED
        execution_log.save(update_fields=["started_at", "status", "updated_at"])
        return execution_log

    def mark_log_finished(
        self,
        *,
        execution_log: ScheduledQueryExecutionLog,
        status: str,
        error_message: str = "",
        query_execution=None,
    ) -> ScheduledQueryExecutionLog:
        """Отмечает завершение выполнения auto-запроса и результат запуска.

        Args:
            execution_log: Лог запуска, который обновляется.
            status: Финальный статус (`success`/`failed`/`skipped`).
            error_message: Текст ошибки, если запуск завершился ошибкой.
            query_execution: Ссылка на QueryExecution, если он создан.

        Returns:
            ScheduledQueryExecutionLog: Обновленная запись журнала запуска.
        """

        # Установка финального времени завершения задачи.
        execution_log.finished_at = timezone.now()
        # Установка итогового статуса запуска.
        execution_log.status = status
        # Установка ошибки, если она была.
        execution_log.error_message = error_message
        # Привязка факта выполнения запроса.
        execution_log.query_execution = query_execution
        execution_log.save(update_fields=["finished_at", "status", "error_message", "query_execution", "updated_at"])
        return execution_log
