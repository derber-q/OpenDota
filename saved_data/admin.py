"""Admin registrations for saved datasets."""

# Импорт admin для регистрации моделей приложения в админке Django.
from django.contrib import admin

# Импорт модели SavedDataset для управления сохраненными ответами API.
from saved_data.models import SavedDataset


@admin.register(SavedDataset)
class SavedDatasetAdmin(admin.ModelAdmin):
    """Админ-конфигурация модели сохраненных наборов данных."""

    list_display = ("name", "source_type", "created_at", "execution")
    list_filter = ("source_type", "created_at")
    search_fields = ("name", "description", "query_text")
    readonly_fields = ("created_at", "updated_at", "execution", "query_text", "raw_payload", "metadata")
