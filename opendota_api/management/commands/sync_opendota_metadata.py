"""Management command to sync OpenDota OpenAPI metadata."""

# Импорт BaseCommand для реализации кастомной manage.py команды.
from django.core.management.base import BaseCommand

# Импорт сервиса синхронизации OpenAPI метаданных.
from opendota_api.services.openapi_sync import OpenApiSyncService


class Command(BaseCommand):
    """Синхронизирует endpoint и параметры OpenDota из официальной OpenAPI схемы."""

    # Текст помощи для `python manage.py help sync_opendota_metadata`.
    help = "Synchronize OpenDota OpenAPI metadata into local database"

    def handle(self, *args, **options):
        """Запускает процесс синхронизации и печатает итоговый статус.

        Args:
            *args: Позиционные аргументы команды Django.
            **options: Именованные опции команды Django.

        Returns:
            None: Команда выводит статус в stdout/stderr.
        """

        # Инициализация сервиса синхронизации схемы OpenDota.
        service = OpenApiSyncService()
        # Выполнение синхронизации и получение записи журнала.
        sync_log = service.sync()

        # Условный вывод результата в зависимости от статуса синхронизации.
        if sync_log.status == sync_log.STATUS_SUCCESS:
            self.stdout.write(
                self.style.SUCCESS(
                    f"OpenDota metadata synced successfully: "
                    f"{sync_log.endpoint_count} endpoints, {sync_log.parameter_count} parameters"
                )
            )
        else:
            self.stderr.write(
                self.style.ERROR(
                    f"OpenDota metadata sync failed: {sync_log.error_message}"
                )
            )
