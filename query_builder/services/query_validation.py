"""Validation and normalization service for metadata-driven query construction."""

# Импорт dataclass для структурированного результата валидации.
from dataclasses import dataclass
# Импорт typing для строгих аннотаций словарей/списков.
from typing import Any
# Импорт parse/urlencode/urlparse для безопасной сборки и разбора URL.
from urllib.parse import parse_qs, urlencode, urlparse

# Импорт ValidationError для доменного сигнала ошибок валидации.
from django.core.exceptions import ValidationError

# Импорт моделей метаданных endpoint-ов и параметров/ограничений.
from opendota_api.models import ApiEndpointMetadata, ApiParameterConstraint, ApiParameterMetadata


@dataclass
class ValidatedQuery:
    """Нормализованный и провалидированный запрос к OpenDota API."""

    # Endpoint выбранного запроса.
    endpoint: ApiEndpointMetadata
    # Нормализованные path параметры.
    path_params: dict[str, Any]
    # Нормализованные query параметры.
    query_params: dict[str, Any]
    # Итоговый URL preview для UI.
    preview_url: str


class QueryValidationService:
    """Сервис валидации пользовательской сборки запроса по метаданным endpoint-а."""

    def validate_from_post(self, *, endpoint: ApiEndpointMetadata, post_data) -> ValidatedQuery:
        """Валидирует параметры из POST-формы query builder.

        Args:
            endpoint: Выбранный endpoint метаданных.
            post_data: request.POST Django (QueryDict).

        Returns:
            ValidatedQuery: Нормализованный и безопасный запрос.

        Raises:
            ValidationError: При некорректном наборе параметров.
        """

        # Инициализация контейнеров path/query параметров после валидации.
        path_params: dict[str, Any] = {}
        query_params: dict[str, Any] = {}
        # Инициализация словаря ошибок валидации по параметрам.
        errors: dict[str, str] = {}

        # Выборка параметров endpoint-а в стабильном порядке отображения.
        parameters = endpoint.parameters.order_by("-required", "position", "name")

        # Последовательная валидация каждого параметра endpoint-а.
        for parameter in parameters:
            # Инициализация ключа поля формы в стиле `param_{id}`.
            field_key = f"param_{parameter.id}"
            # Инициализация списка сырых значений из POST (поддерживает multi inputs).
            raw_values = [value for value in post_data.getlist(field_key) if value not in ("", None)]

            # Валидация обязательности параметра.
            if parameter.required and not raw_values:
                errors[field_key] = "Параметр обязателен."
                continue

            # Пропуск необязательных пустых параметров.
            if not raw_values:
                continue

            # Нормализация multi/single режима параметра.
            if parameter.allow_multiple:
                normalized_value = [self._coerce_value(parameter=parameter, raw_value=value) for value in raw_values]
            else:
                if len(raw_values) > 1:
                    errors[field_key] = "Параметр принимает только одно значение."
                    continue
                normalized_value = self._coerce_value(parameter=parameter, raw_value=raw_values[0])

            # Валидация enum ограничений, если они описаны в метаданных.
            if parameter.enum_values:
                if parameter.allow_multiple:
                    invalid_values = [value for value in normalized_value if str(value) not in {str(v) for v in parameter.enum_values}]
                    if invalid_values:
                        errors[field_key] = f"Недопустимые значения: {invalid_values}."
                        continue
                else:
                    if str(normalized_value) not in {str(v) for v in parameter.enum_values}:
                        errors[field_key] = f"Значение должно быть одним из: {parameter.enum_values}."
                        continue

            # Разделение validated значений по location (path/query).
            if parameter.location == ApiParameterMetadata.LOCATION_PATH:
                path_params[parameter.name] = normalized_value
            elif parameter.location == ApiParameterMetadata.LOCATION_QUERY:
                query_params[parameter.name] = normalized_value

        # Валидация дополнительных зависимостей и конфликтов параметров.
        self._validate_constraints(endpoint=endpoint, path_params=path_params, query_params=query_params, errors=errors)

        # Выброс ValidationError при накопленных ошибках.
        if errors:
            raise ValidationError(errors)

        # Построение preview URL на основе нормализованных значений.
        preview_url = self.build_preview_url(endpoint=endpoint, path_params=path_params, query_params=query_params)

        # Возврат validated результата для выполнения/сохранения.
        return ValidatedQuery(
            endpoint=endpoint,
            path_params=path_params,
            query_params=query_params,
            preview_url=preview_url,
        )

    def validate_from_manual_url(self, *, manual_url: str) -> ValidatedQuery:
        """Валидирует ручной URL и сопоставляет его с metadata endpoint-ом.

        Args:
            manual_url: Полный URL OpenDota API, введенный пользователем.

        Returns:
            ValidatedQuery: Нормализованное представление ручного URL.

        Raises:
            ValidationError: При невозможности сопоставления URL с известными endpoint-ами.
        """

        # Парсинг URL на компоненты path/query.
        parsed = urlparse(manual_url.strip())
        # Инициализация path-части URL.
        path = parsed.path
        # Нормализация path относительно `/api` префикса OpenDota.
        if path.startswith("/api"):
            path = path[4:]
        if not path.startswith("/"):
            path = f"/{path}"

        # Инициализация словаря query-параметров из URL строки.
        query_dict = parse_qs(parsed.query, keep_blank_values=False)

        # Поиск endpoint-а по path-шаблону и извлечение path параметров.
        endpoint, path_params = self._match_endpoint_by_path(path)
        if endpoint is None:
            raise ValidationError({"manual_query_url": "URL не совпадает ни с одним известным endpoint OpenDota."})

        # Нормализация query значений под metadata типы.
        normalized_query: dict[str, Any] = {}
        for parameter in endpoint.parameters.filter(location=ApiParameterMetadata.LOCATION_QUERY):
            raw_values = query_dict.get(parameter.name, [])
            if not raw_values:
                continue
            if parameter.allow_multiple:
                normalized_query[parameter.name] = [
                    self._coerce_value(parameter=parameter, raw_value=value) for value in raw_values
                ]
            else:
                normalized_query[parameter.name] = self._coerce_value(parameter=parameter, raw_value=raw_values[0])

        # Валидация зависимостей/конфликтов после нормализации.
        errors: dict[str, str] = {}
        self._validate_constraints(endpoint=endpoint, path_params=path_params, query_params=normalized_query, errors=errors)
        if errors:
            raise ValidationError(errors)

        # Построение нормализованного preview URL.
        preview_url = self.build_preview_url(endpoint=endpoint, path_params=path_params, query_params=normalized_query)
        return ValidatedQuery(
            endpoint=endpoint,
            path_params=path_params,
            query_params=normalized_query,
            preview_url=preview_url,
        )

    def build_preview_url(
        self,
        *,
        endpoint: ApiEndpointMetadata,
        path_params: dict[str, Any],
        query_params: dict[str, Any],
    ) -> str:
        """Строит итоговый URL preview по endpoint шаблону и параметрам.

        Args:
            endpoint: Endpoint metadata.
            path_params: Path параметры.
            query_params: Query параметры.

        Returns:
            str: Итоговый URL preview.
        """

        # Инициализация рабочей строки path для подстановки `{path_param}`.
        final_path = endpoint.path
        for key, value in path_params.items():
            # Замена токена path-параметра на фактическое значение.
            final_path = final_path.replace("{" + key + "}", str(value))

        # Проверка, что не осталось неподставленных токенов path-параметров.
        if "{" in final_path or "}" in final_path:
            raise ValidationError({"endpoint": "Не заполнены обязательные path-параметры."})

        # Подготовка query dict для корректной сериализации list значений.
        encoded_query = urlencode(query_params, doseq=True)
        # Формирование полного preview URL.
        if encoded_query:
            return f"https://api.opendota.com/api{final_path}?{encoded_query}"
        return f"https://api.opendota.com/api{final_path}"

    def _validate_constraints(
        self,
        *,
        endpoint: ApiEndpointMetadata,
        path_params: dict[str, Any],
        query_params: dict[str, Any],
        errors: dict[str, str],
    ) -> None:
        """Проверяет конфликты и зависимости параметров из таблицы ограничений.

        Args:
            endpoint: Endpoint metadata.
            path_params: Нормализованные path параметры.
            query_params: Нормализованные query параметры.
            errors: Словарь ошибок, который пополняется методом.

        Returns:
            None: Ошибки добавляются в `errors`.
        """

        # Объединение path/query параметров в единый lookup словарь.
        selected_params = {**path_params, **query_params}

        # Загрузка всех ограничений текущего endpoint-а.
        constraints = ApiParameterConstraint.objects.filter(endpoint=endpoint).select_related(
            "source_parameter", "target_parameter"
        )

        # Применение каждого ограничения к выбранным параметрам.
        for constraint in constraints:
            source_name = constraint.source_parameter.name
            target_name = constraint.target_parameter.name

            # Пропуск, если source параметр не выбран.
            if source_name not in selected_params:
                continue

            # Проверка фильтра source_values (если задан).
            if constraint.source_values:
                source_value = selected_params.get(source_name)
                source_values = source_value if isinstance(source_value, list) else [source_value]
                if not any(str(value) in {str(x) for x in constraint.source_values} for value in source_values):
                    continue

            # Логика конфликта: source и target не могут быть одновременно.
            if constraint.relation_type == ApiParameterConstraint.RELATION_CONFLICTS:
                if target_name in selected_params:
                    error_key = f"constraint_{source_name}_{target_name}"
                    errors[error_key] = (
                        constraint.message_ru
                        or f"Параметры `{source_name}` и `{target_name}` нельзя использовать одновременно."
                    )

            # Логика зависимости: source требует target.
            if constraint.relation_type == ApiParameterConstraint.RELATION_REQUIRES:
                if target_name not in selected_params:
                    error_key = f"constraint_{source_name}_{target_name}"
                    errors[error_key] = (
                        constraint.message_ru or f"Параметр `{source_name}` требует заполнения `{target_name}`."
                    )

    def _coerce_value(self, *, parameter: ApiParameterMetadata, raw_value: str) -> Any:
        """Приводит сырое строковое значение к типу параметра из metadata.

        Args:
            parameter: Описание параметра endpoint-а.
            raw_value: Сырое строковое значение из формы.

        Returns:
            Any: Значение в типе integer/number/boolean/string.

        Raises:
            ValidationError: При ошибке приведения типа.
        """

        # Приведение integer параметров.
        if parameter.data_type == ApiParameterMetadata.TYPE_INTEGER:
            try:
                return int(raw_value)
            except ValueError as exc:
                raise ValidationError({parameter.name: "Ожидалось целое число."}) from exc

        # Приведение number параметров.
        if parameter.data_type == ApiParameterMetadata.TYPE_NUMBER:
            try:
                return float(raw_value)
            except ValueError as exc:
                raise ValidationError({parameter.name: "Ожидалось число."}) from exc

        # Приведение boolean параметров.
        if parameter.data_type == ApiParameterMetadata.TYPE_BOOLEAN:
            normalized = str(raw_value).strip().lower()
            if normalized in {"1", "true", "yes", "on"}:
                return True
            if normalized in {"0", "false", "no", "off"}:
                return False
            raise ValidationError({parameter.name: "Ожидалось булево значение true/false."})

        # Приведение элементов массивов по item_type (если параметр задан как array).
        if parameter.data_type == ApiParameterMetadata.TYPE_ARRAY:
            if parameter.item_type == ApiParameterMetadata.TYPE_INTEGER:
                try:
                    return int(raw_value)
                except ValueError as exc:
                    raise ValidationError({parameter.name: "Ожидалось целое число в массиве."}) from exc
            if parameter.item_type == ApiParameterMetadata.TYPE_NUMBER:
                try:
                    return float(raw_value)
                except ValueError as exc:
                    raise ValidationError({parameter.name: "Ожидалось число в массиве."}) from exc
            if parameter.item_type == ApiParameterMetadata.TYPE_BOOLEAN:
                normalized = str(raw_value).strip().lower()
                if normalized in {"1", "true", "yes", "on"}:
                    return True
                if normalized in {"0", "false", "no", "off"}:
                    return False
                raise ValidationError({parameter.name: "Ожидалось булево значение в массиве."})
            return str(raw_value)

        # Fallback на строку для string/object/прочих типов.
        return str(raw_value)

    def _match_endpoint_by_path(self, path: str) -> tuple[ApiEndpointMetadata | None, dict[str, Any]]:
        """Подбирает endpoint metadata по реальному path и извлекает path-параметры.

        Args:
            path: Реальный path из URL.

        Returns:
            tuple: Endpoint и словарь path параметров.
        """

        # Инициализация списка активных GET endpoint-ов OpenDota.
        candidates = ApiEndpointMetadata.objects.filter(is_active=True, method="GET").order_by("path")

        # Последовательный поиск совпадения path с шаблонами endpoint-ов.
        for endpoint in candidates:
            endpoint_parts = [part for part in endpoint.path.strip("/").split("/") if part]
            incoming_parts = [part for part in path.strip("/").split("/") if part]
            if len(endpoint_parts) != len(incoming_parts):
                continue

            # Инициализация контейнера извлеченных path-параметров.
            extracted_params: dict[str, Any] = {}
            matched = True
            for endpoint_part, incoming_part in zip(endpoint_parts, incoming_parts):
                if endpoint_part.startswith("{") and endpoint_part.endswith("}"):
                    param_name = endpoint_part.strip("{}")
                    extracted_params[param_name] = incoming_part
                elif endpoint_part != incoming_part:
                    matched = False
                    break

            if matched:
                return endpoint, extracted_params

        return None, {}
