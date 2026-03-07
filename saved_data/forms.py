"""Forms for saved dataset creation and filtering."""

# Импорт forms для декларации Django-форм приложения saved_data.
from django import forms

# Импорт модели SavedDataset для model-form сохранения результатов.
from saved_data.models import SavedDataset


class SaveDatasetForm(forms.ModelForm):
    """Форма сохранения результата выполненного запроса в БД."""

    class Meta:
        """Мета-настройки формы сохранения dataset-а."""

        # Модель, в которую сохраняем данные формы.
        model = SavedDataset
        # Поля, доступные пользователю при сохранении.
        fields = ["name", "description"]


class DatasetListFilterForm(forms.Form):
    """Форма фильтрации списка сохраненных datasets."""

    # Поле текстового поиска по названию и URL запроса.
    search = forms.CharField(label="Поиск", required=False, max_length=255)
    # Поле сортировки таблицы списка datasets.
    ordering = forms.ChoiceField(
        label="Сортировка",
        required=False,
        choices=[
            ("-created_at", "Сначала новые"),
            ("created_at", "Сначала старые"),
            ("name", "Название А-Я"),
            ("-name", "Название Я-А"),
        ],
        initial="-created_at",
    )
