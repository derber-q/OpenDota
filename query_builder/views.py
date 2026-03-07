"""Views for metadata-driven query builder workflows."""

# Импорт json для передачи prefill-значений шаблона в frontend.
import json

# Импорт messages для пользовательских уведомлений в UI.
from django.contrib import messages
# Импорт ValidationError для перехвата ошибок сервисной валидации.
from django.core.exceptions import ValidationError
# Импорт JsonResponse для AJAX ответов preview/import.
from django.http import JsonResponse
# Импорт get_object_or_404/redirect/render для стандартного web-flow.
from django.shortcuts import get_object_or_404, redirect, render
# Импорт reverse для генерации URL редиректов.
from django.urls import reverse

# Импорт endpoint/parameter моделей для построения конструктора.
from opendota_api.models import ApiEndpointMetadata, ApiParameterConstraint
# Импорт форм query_builder приложения.
from query_builder.forms import QueryBuilderEndpointForm, QueryTemplateForm
# Импорт моделей шаблонов и исполнений.
from query_builder.models import QueryExecution, QueryTemplate
# Импорт helper-а отображения endpoint в UI конструктора.
from query_builder.services.endpoint_presentation import get_endpoint_short_description
# Импорт helper-а отображения параметров endpoint-а в человеко-понятном виде.
from query_builder.services.parameter_presentation import attach_parameter_ui_descriptions
# Импорт сервиса исполнения validated запроса.
from query_builder.services.query_execution import QueryExecutionService
# Импорт сервиса сохранения шаблонов.
from query_builder.services.template_service import QueryTemplateService
# Импорт сервиса валидации и сборки preview URL.
from query_builder.services.query_validation import QueryValidationService
# Импорт формы сохранения dataset из результата исполнения.
from saved_data.forms import SaveDatasetForm
# Импорт SavedDataset для блока импорта значений из БД в параметры.
from saved_data.models import SavedDataset


# Инициализация сервисов как переиспользуемых singleton-подобных объектов модуля.
query_validation_service = QueryValidationService()
query_execution_service = QueryExecutionService()
query_template_service = QueryTemplateService()


def builder_view(request):
    """Отображает главный экран конструктора запросов OpenDota.

    Args:
        request: Текущий HTTP-запрос пользователя.

    Returns:
        HttpResponse: Отрендеренная страница конструктора.
    """

    # Инициализация формы выбора endpoint-а.
    endpoint_form = QueryBuilderEndpointForm(request.GET or None)
    # Инициализация выбранного endpoint-а (если форма валидна).
    selected_endpoint = endpoint_form.cleaned_data.get("endpoint") if endpoint_form.is_valid() else None

    # Выборка списка избранных шаблонов для бокового блока UI.
    favorite_templates = QueryTemplate.objects.select_related("endpoint").filter(is_favorite=True).order_by("name")
    # Выборка последних исполнений запросов для быстрого контроля истории.
    recent_executions = QueryExecution.objects.select_related("endpoint").order_by("-created_at")[:20]
    # Выборка последних сохраненных dataset-ов для диалога импорта значений.
    import_datasets = SavedDataset.objects.order_by("-created_at")[:50]

    # Инициализация prefill шаблона (если выбран в query string).
    prefill_template = None
    prefill_values = {}
    # Инициализация описания выбранного endpoint-а для блока аргументов.
    selected_endpoint_description = ""
    template_id = request.GET.get("template")
    if selected_endpoint and template_id:
        prefill_template = QueryTemplate.objects.filter(id=template_id, endpoint=selected_endpoint).first()
        if prefill_template:
            prefill_values = _build_prefill_values(endpoint=selected_endpoint, template=prefill_template)
    if selected_endpoint:
        # Подготовка краткого описания выбранного endpoint-а для UI.
        selected_endpoint_description = get_endpoint_short_description(endpoint=selected_endpoint)

    # Поиск execution результата для отображения блока ответа после запуска.
    execution_id = request.GET.get("execution")
    selected_execution = QueryExecution.objects.filter(id=execution_id).first() if execution_id else None

    # Формирование общего контекста главного экрана конструктора.
    context = {
        "endpoint_form": endpoint_form,
        "selected_endpoint": selected_endpoint,
        "favorite_templates": favorite_templates,
        "recent_executions": recent_executions,
        "prefill_template": prefill_template,
        "prefill_values_json": json.dumps(prefill_values, ensure_ascii=False),
        "selected_execution": selected_execution,
        "selected_endpoint_description": selected_endpoint_description,
        "save_template_form": QueryTemplateForm(),
        "save_dataset_form": SaveDatasetForm(),
        "import_datasets": import_datasets,
    }

    # Добавление параметров и ограничений, если endpoint уже выбран.
    if selected_endpoint:
        context.update(_build_endpoint_parameters_context(selected_endpoint))

    return render(request, "query_builder/builder.html", context)


def preview_view(request):
    """Возвращает AJAX-предпросмотр итогового URL после серверной валидации.

    Args:
        request: Текущий HTTP-запрос пользователя.

    Returns:
        JsonResponse: Результат валидации и URL предпросмотра.
    """

    # Базовая проверка HTTP-метода endpoint-а preview.
    if request.method != "POST":
        return JsonResponse({"ok": False, "errors": {"method": "Используйте POST."}}, status=405)

    # Получение ID endpoint-а из payload формы.
    endpoint_id = request.POST.get("endpoint_id")
    endpoint = ApiEndpointMetadata.objects.filter(id=endpoint_id, is_active=True).first()
    if endpoint is None:
        return JsonResponse({"ok": False, "errors": {"endpoint": "Endpoint не найден."}}, status=400)

    try:
        # Выполнение строгой валидации пользовательского набора параметров.
        validated_query = query_validation_service.validate_from_post(endpoint=endpoint, post_data=request.POST)
    except ValidationError as exc:
        # Возврат деталей ошибок валидации для отображения в UI.
        return JsonResponse({"ok": False, "errors": exc.message_dict}, status=400)

    # Возврат успешного preview URL.
    return JsonResponse({"ok": True, "preview_url": validated_query.preview_url})


def execute_view(request):
    """Выполняет запрос из конструктора и возвращает страницу с результатом.

    Args:
        request: Текущий HTTP-запрос пользователя.

    Returns:
        HttpResponse: Результирующая страница конструктора с блоком ответа.
    """

    # Допуск только POST-запроса для исполнения.
    if request.method != "POST":
        return redirect("query_builder:builder")

    # Поиск выбранного endpoint-а по endpoint_id из формы.
    endpoint_id = request.POST.get("endpoint_id")
    endpoint = get_object_or_404(ApiEndpointMetadata, id=endpoint_id, is_active=True)

    try:
        # Серверная валидация параметров перед фактическим запуском OpenDota запроса.
        validated_query = query_validation_service.validate_from_post(endpoint=endpoint, post_data=request.POST)
        # Выполнение validated query и запись факта исполнения.
        execution = query_execution_service.execute(
            validated_query=validated_query,
            execution_type=QueryExecution.EXECUTION_TYPE_MANUAL,
            query_template=None,
            scheduled_query=None,
        )
        # Показ успешного/ошибочного уведомления по статусу исполнения.
        if execution.is_success:
            messages.success(request, "Запрос успешно выполнен.")
        else:
            messages.error(request, f"Запрос выполнен с ошибкой: {execution.error_message}")
    except ValidationError as exc:
        # Возврат на builder с ошибкой валидации параметров.
        messages.error(request, f"Ошибка валидации запроса: {exc.message_dict}")
        return redirect(f"{reverse('query_builder:builder')}?endpoint={endpoint.id}")

    # Редирект на builder, привязанный к выполненному execution id.
    return redirect(f"{reverse('query_builder:builder')}?endpoint={endpoint.id}&execution={execution.id}")


def save_template_view(request):
    """Сохраняет текущую конфигурацию запроса как избранный шаблон."""

    # Допуск только POST-запроса для создания template.
    if request.method != "POST":
        return redirect("query_builder:builder")

    # Поиск endpoint-а по форме сохранения шаблона.
    endpoint_id = request.POST.get("endpoint_id")
    endpoint = get_object_or_404(ApiEndpointMetadata, id=endpoint_id, is_active=True)

    # Валидация метаданных шаблона (имя/описание/избранное).
    template_form = QueryTemplateForm(request.POST)
    if not template_form.is_valid():
        messages.error(request, f"Не удалось сохранить шаблон: {template_form.errors.as_json()}")
        return redirect(f"{reverse('query_builder:builder')}?endpoint={endpoint.id}")

    try:
        # Валидация параметров запроса перед сохранением в template структуру.
        validated_query = query_validation_service.validate_from_post(endpoint=endpoint, post_data=request.POST)
        # Создание записи шаблона запроса в БД.
        query_template_service.save_template(
            validated_query=validated_query,
            name=template_form.cleaned_data["name"],
            description=template_form.cleaned_data.get("description", ""),
            is_favorite=template_form.cleaned_data.get("is_favorite", True),
        )
        messages.success(request, "Шаблон запроса сохранен в избранное.")
    except ValidationError as exc:
        messages.error(request, f"Шаблон не сохранен: {exc.message_dict}")

    return redirect(f"{reverse('query_builder:builder')}?endpoint={endpoint.id}")


def remove_template_view(request, template_id: int):
    """Удаляет шаблон запроса из избранных."""

    # Поиск шаблона по id или возврат 404.
    template = get_object_or_404(QueryTemplate, id=template_id)
    # Удаление шаблона из БД.
    template.delete()
    messages.info(request, "Шаблон удален.")
    return redirect("query_builder:builder")


def apply_template_view(request, template_id: int):
    """Применяет шаблон, подставляя endpoint и значения параметров в конструктор."""

    # Поиск шаблона по id или возврат 404.
    template = get_object_or_404(QueryTemplate.objects.select_related("endpoint"), id=template_id)
    # Редирект в builder с endpoint и template id для prefill.
    target_url = f"{reverse('query_builder:builder')}?endpoint={template.endpoint_id}&template={template.id}"
    return redirect(target_url)


def execution_result_partial_view(request):
    """Возвращает HTMX/AJAX partial с последним execution из query string."""

    # Получение execution id из query string.
    execution_id = request.GET.get("execution")
    if not execution_id:
        return render(request, "query_builder/partials/execution_result.html", {"execution": None})

    # Поиск записи execution по id.
    execution = QueryExecution.objects.filter(id=execution_id).first()
    context = {
        "execution": execution,
        "save_dataset_form": SaveDatasetForm(),
    }
    return render(request, "query_builder/partials/execution_result.html", context)


def _build_endpoint_parameters_context(endpoint: ApiEndpointMetadata) -> dict:
    """Готовит контекст параметров endpoint-а и их ограничений для UI конструктора.

    Args:
        endpoint: Выбранный endpoint метаданных.

    Returns:
        dict: Контекст списков path/query параметров и зависимостей.
    """

    # Получение параметров endpoint-а в стабильном порядке отображения.
    raw_parameters = list(endpoint.parameters.order_by("-required", "position", "name"))
    # Подготовка UI-описаний параметров в сервисном presentation-слое.
    parameters = attach_parameter_ui_descriptions(endpoint=endpoint, parameters=raw_parameters)

    # Получение ограничений параметров endpoint-а (conflicts/requires).
    constraints = ApiParameterConstraint.objects.filter(endpoint=endpoint).select_related(
        "source_parameter", "target_parameter"
    )

    # Построение map ограничений по source parameter id.
    constraint_map: dict[int, dict[str, list[dict[str, str]]]] = {}
    # Построение map с готовыми строками target ids для data-атрибутов frontend.
    frontend_constraint_map: dict[int, dict[str, str]] = {}
    for constraint in constraints:
        source_id = constraint.source_parameter_id
        target_id = constraint.target_parameter_id
        constraint_map.setdefault(source_id, {"conflicts": [], "requires": []})
        relation_bucket = "conflicts" if constraint.relation_type == ApiParameterConstraint.RELATION_CONFLICTS else "requires"
        constraint_map[source_id][relation_bucket].append(
            {
                "target_id": str(target_id),
                "message": constraint.message_ru,
            }
        )

    # Построение готовых строковых списков id для data-атрибутов JS.
    for source_id, payload in constraint_map.items():
        conflict_ids = ",".join(item["target_id"] for item in payload["conflicts"])
        require_ids = ",".join(item["target_id"] for item in payload["requires"])
        frontend_constraint_map[source_id] = {
            "conflicts_ids": conflict_ids,
            "requires_ids": require_ids,
        }

    # Разделение параметров по location для отдельного отображения path/query.
    path_parameters = [parameter for parameter in parameters if parameter.location == "path"]
    query_parameters = [parameter for parameter in parameters if parameter.location == "query"]

    # Возврат подготовленного контекста параметров endpoint-а.
    return {
        "path_parameters": path_parameters,
        "query_parameters": query_parameters,
        "constraints_map": constraint_map,
        "frontend_constraint_map": frontend_constraint_map,
    }


def _build_prefill_values(*, endpoint: ApiEndpointMetadata, template: QueryTemplate) -> dict[str, list[str]]:
    """Строит map prefill значений template-а в ключи полей builder-формы.

    Args:
        endpoint: Endpoint выбранного шаблона.
        template: Шаблон запроса с сохраненными параметрами.

    Returns:
        dict[str, list[str]]: Словарь `param_<id> -> [values]`.
    """

    # Инициализация результирующего словаря prefill значений.
    prefill_values: dict[str, list[str]] = {}
    # Объединение path/query параметров шаблона в единый lookup.
    stored_params = {**(template.path_params or {}), **(template.query_params or {})}

    # Заполнение prefill map по параметрам endpoint-а.
    for parameter in endpoint.parameters.all():
        if parameter.name not in stored_params:
            continue
        raw_value = stored_params[parameter.name]
        field_key = f"param_{parameter.id}"
        if isinstance(raw_value, list):
            prefill_values[field_key] = [str(value) for value in raw_value]
        else:
            prefill_values[field_key] = [str(raw_value)]

    return prefill_values
