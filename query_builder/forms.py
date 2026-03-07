"""Forms for query builder interactions."""

# Импорт forms для декларации Django форм и валидации пользовательского ввода.
from django import forms

# Импорт endpoint модели для выбора доступного API endpoint-а.
from opendota_api.models import ApiEndpointMetadata
# Импорт QueryTemplate для сохранения избранных шаблонов.
from query_builder.models import QueryTemplate
# Импорт helper-а формирования labels endpoint-ов с RU описаниями.
from query_builder.services.endpoint_presentation import build_endpoint_choice_label
# Импорт SavedDataset для импорта значений параметров из БД.
from saved_data.models import SavedDataset


class EndpointModelChoiceField(forms.ModelChoiceField):
    """Поле выбора endpoint-а с расширенным label на основе metadata."""

    def label_from_instance(self, obj: ApiEndpointMetadata) -> str:
        """Формирует человекочитаемый label endpoint-а для select options.

        Args:
            obj: Экземпляр endpoint метаданных OpenDota.

        Returns:
            str: Текст option c методом, путем и коротким описанием.
        """

        # Возврат metadata-driven label с кратким описанием endpoint-а.
        return build_endpoint_choice_label(endpoint=obj)


class QueryBuilderEndpointForm(forms.Form):
    """Форма выбора endpoint-а для построения запроса."""

    # Поле выбора endpoint-а из синхронизированных активных метаданных.
    endpoint = EndpointModelChoiceField(
        label="Endpoint",
        queryset=ApiEndpointMetadata.objects.filter(is_active=True).order_by("path"),
        empty_label="Выберите endpoint",
        required=True,
    )


class QueryTemplateForm(forms.ModelForm):
    """Форма сохранения текущего запроса как избранного шаблона."""

    class Meta:
        """Мета-настройки QueryTemplateForm."""

        # Модель, в которую сохраняется форма.
        model = QueryTemplate
        # Разрешенные поля пользовательского ввода.
        fields = ["name", "description", "is_favorite"]


class ImportValuesForm(forms.Form):
    """Форма извлечения значений из сохраненного dataset по JSON-пути."""

    # Выбор сохраненного dataset-а, откуда будут импортированы значения.
    dataset = forms.ModelChoiceField(
        label="Набор данных",
        queryset=SavedDataset.objects.all().order_by("-created_at"),
        required=True,
    )
    # Поле JSON-пути до значения/массива в структуре raw_payload.
    json_path = forms.CharField(
        label="JSON путь",
        max_length=255,
        required=True,
        help_text="Пример: data.players[*].account_id или result.0.id",
    )
    # Поле ожидаемого типа для дополнительной валидации импорта.
    expected_type = forms.ChoiceField(
        label="Ожидаемый тип",
        choices=[
            ("string", "Строка"),
            ("integer", "Целое число"),
            ("number", "Число"),
            ("boolean", "Булево"),
            ("array", "Массив"),
        ],
        required=True,
    )
