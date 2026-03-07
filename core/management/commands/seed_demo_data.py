"""Management command for creating safe demo entities after metadata sync."""

# Импорт BaseCommand для определения кастомной manage.py команды.
from django.core.management.base import BaseCommand

# Импорт endpoint модели для выбора подходящей основы demo шаблона.
from opendota_api.models import ApiEndpointMetadata
# Импорт QueryTemplate для создания демонстрационного избранного запроса.
from query_builder.models import QueryTemplate


class Command(BaseCommand):
    """Создает базовые demo-данные для первого запуска локального проекта."""

    help = "Create demo template data if OpenDota metadata already synced"

    def handle(self, *args, **options):
        """Выполняет idempotent создание demo данных.

        Args:
            *args: Позиционные аргументы команды.
            **options: Именованные опции команды.

        Returns:
            None: Команда печатает результат в stdout.
        """

        # Поиск первого активного endpoint-а для демонстрационного шаблона.
        endpoint = ApiEndpointMetadata.objects.filter(is_active=True).order_by("path").first()
        if endpoint is None:
            self.stdout.write(
                self.style.WARNING(
                    "Demo data skipped: no metadata endpoints found. Run sync_opendota_metadata first."
                )
            )
            return

        # Создание demo шаблона только если его еще нет (idempotent).
        template, created = QueryTemplate.objects.get_or_create(
            endpoint=endpoint,
            name="Demo template",
            defaults={
                "description": "Демонстрационный шаблон, созданный seed-командой.",
                "path_params": {},
                "query_params": {},
                "preview_url": f"https://api.opendota.com/api{endpoint.path}",
                "is_favorite": True,
            },
        )

        # Печать результата выполнения seed команды.
        if created:
            self.stdout.write(self.style.SUCCESS(f"Demo template created: {template.id}"))
        else:
            self.stdout.write(self.style.WARNING(f"Demo template already exists: {template.id}"))
