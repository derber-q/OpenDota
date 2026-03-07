"""Forms for creating and editing scheduled automated queries."""

# Импорт forms для декларации и серверной валидации формы расписания.
from django import forms
# Импорт timezone для расчета следующего запуска при сохранении формы.
from django.utils import timezone

# Импорт QueryValidationService для строгой проверки ручного URL.
from query_builder.services.query_validation import QueryValidationService
# Импорт ScheduledQuery модель расписаний.
from scheduled_queries.models import ScheduledQuery


class ScheduledQueryForm(forms.ModelForm):
    """Форма создания/редактирования регулярного автоматического запроса."""

    class Meta:
        """Мета-настройки ScheduledQueryForm."""

        # Модель формы для сохранения расписаний.
        model = ScheduledQuery
        # Полный список полей, доступных в UI формы.
        fields = [
            "name",
            "description",
            "is_active",
            "schedule_type",
            "interval_value",
            "interval_unit",
            "cron_expression",
            "source_type",
            "query_template",
            "manual_query_url",
        ]

    def clean(self):
        """Выполняет валидацию источника запроса и расписания.

        Returns:
            dict: Очищенные данные формы.

        Raises:
            forms.ValidationError: При некорректном URL или расписании.
        """

        # Выполнение базовой валидации ModelForm.
        cleaned_data = super().clean()
        # Инициализация сервиса валидации query URL/параметров.
        validation_service = QueryValidationService()

        # Извлечение источника запроса (template/manual).
        source_type = cleaned_data.get("source_type")
        query_template = cleaned_data.get("query_template")
        manual_query_url = (cleaned_data.get("manual_query_url") or "").strip()

        # Валидация template-режима источника запроса.
        if source_type == ScheduledQuery.SOURCE_TEMPLATE:
            if not query_template:
                self.add_error("query_template", "Выберите шаблон запроса.")
            else:
                # Сохранение нормализованной структуры запроса из шаблона в cleaned_data.
                cleaned_data["resolved_endpoint"] = query_template.endpoint
                cleaned_data["resolved_path_params"] = query_template.path_params
                cleaned_data["resolved_query_params"] = query_template.query_params

        # Валидация manual URL режима источника запроса.
        if source_type == ScheduledQuery.SOURCE_MANUAL:
            if not manual_query_url:
                self.add_error("manual_query_url", "Укажите URL запроса.")
            else:
                try:
                    validated_query = validation_service.validate_from_manual_url(manual_url=manual_query_url)
                    cleaned_data["resolved_endpoint"] = validated_query.endpoint
                    cleaned_data["resolved_path_params"] = validated_query.path_params
                    cleaned_data["resolved_query_params"] = validated_query.query_params
                    cleaned_data["manual_query_url"] = validated_query.preview_url
                except Exception as exc:  # pylint: disable=broad-exception-caught
                    self.add_error("manual_query_url", f"Некорректный URL: {exc}")

        return cleaned_data

    def save(self, commit=True):
        """Сохраняет расписание и вычисляет `next_run_at`.

        Args:
            commit: Флаг немедленного сохранения в БД.

        Returns:
            ScheduledQuery: Экземпляр сохраненного расписания.
        """

        # Получение несохраненного экземпляра модели из ModelForm.
        instance: ScheduledQuery = super().save(commit=False)

        # Перенос resolved endpoint/path/query из clean() в model instance.
        instance.endpoint = self.cleaned_data.get("resolved_endpoint")
        instance.path_params = self.cleaned_data.get("resolved_path_params", {})
        instance.query_params = self.cleaned_data.get("resolved_query_params", {})

        # Расчет следующего запуска при создании или изменении расписания.
        reference_time = timezone.now()
        instance.next_run_at = instance.calculate_next_run(reference_time=reference_time)

        # Вызов model clean для окончательной валидации перед сохранением.
        instance.full_clean()
        if commit:
            instance.save()
        return instance
