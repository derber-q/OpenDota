"""Views for listing, viewing and extracting values from saved datasets."""

# Импорт messages для отображения результатов пользовательских действий.
from django.contrib import messages
# Импорт JsonResponse для AJAX-эндпоинтов извлечения значений.
from django.http import JsonResponse
# Импорт get_object_or_404/redirect/render для стандартного web-flow.
from django.shortcuts import get_object_or_404, redirect, render
# Импорт Q для поиска по нескольким полям в списке datasets.
from django.db.models import Q

# Импорт SaveDatasetForm и фильтра списка.
from saved_data.forms import DatasetListFilterForm, SaveDatasetForm
# Импорт SavedDataset модели.
from saved_data.models import SavedDataset
# Импорт сервиса сохранения dataset-а из execution.
from saved_data.services.dataset_service import SavedDatasetService
# Импорт сервиса извлечения значений по JSON пути.
from saved_data.services.extraction import ExtractionError, ensure_expected_type, extract_values_by_path
# Импорт сервиса построения контекста viewer.
from saved_data.services.viewer import build_viewer_context

# Импорт QueryExecution модели для сохранения результата выполнения в БД.
from query_builder.models import QueryExecution


# Инициализация сервиса сохранения dataset-ов.
saved_dataset_service = SavedDatasetService()


def dataset_list_view(request):
    """Отображает список сохраненных dataset-ов с поиском и сортировкой.

    Args:
        request: Текущий HTTP-запрос пользователя.

    Returns:
        HttpResponse: HTML страница списка сохраненных данных.
    """

    # Инициализация базового queryset сохраненных результатов.
    queryset = SavedDataset.objects.select_related("execution").all()
    # Инициализация формы фильтров списка из GET параметров.
    filter_form = DatasetListFilterForm(request.GET or None)

    if filter_form.is_valid():
        # Получение поисковой строки из формы фильтров.
        search_value = (filter_form.cleaned_data.get("search") or "").strip()
        if search_value:
            queryset = queryset.filter(
                Q(name__icontains=search_value)
                | Q(query_text__icontains=search_value)
                | Q(description__icontains=search_value)
            )

        # Применение сортировки из формы фильтров.
        ordering = filter_form.cleaned_data.get("ordering") or "-created_at"
        queryset = queryset.order_by(ordering)

    # Формирование контекста страницы списка dataset-ов.
    context = {
        "filter_form": filter_form,
        "datasets": queryset,
    }
    return render(request, "saved_data/list.html", context)


def dataset_detail_view(request, dataset_id: int):
    """Отображает детальный универсальный просмотрщик сохраненного dataset-а.

    Args:
        request: Текущий HTTP-запрос пользователя.
        dataset_id: Идентификатор открываемого dataset-а.

    Returns:
        HttpResponse: HTML страница детального просмотра dataset-а.
    """

    # Получение dataset-а по ID или возврат 404.
    dataset = get_object_or_404(SavedDataset, id=dataset_id)
    # Построение универсального контекста viewer по raw payload.
    viewer_context = build_viewer_context(dataset.raw_payload)

    # Формирование итогового контекста detail-страницы.
    context = {
        "dataset": dataset,
        **viewer_context,
    }
    return render(request, "saved_data/detail.html", context)


def save_from_execution_view(request, execution_id: int):
    """Сохраняет QueryExecution как SavedDataset по пользовательскому имени."""

    # Допуск только POST-запросов для создания dataset-а.
    if request.method != "POST":
        return redirect("query_builder:builder")

    # Получение execution записи по идентификатору.
    execution = get_object_or_404(QueryExecution, id=execution_id)
    # Валидация формы сохранения dataset-а.
    form = SaveDatasetForm(request.POST)
    if not form.is_valid():
        messages.error(request, f"Не удалось сохранить результат: {form.errors.as_json()}")
        return redirect("query_builder:builder")

    # Сохранение dataset-а через сервисный слой.
    dataset = saved_dataset_service.save_from_execution(
        execution=execution,
        name=form.cleaned_data["name"],
        description=form.cleaned_data.get("description", ""),
    )
    messages.success(request, "Результат запроса сохранен в базе данных.")
    return redirect("saved_data:detail", dataset_id=dataset.id)


def extract_values_view(request):
    """Извлекает значения из сохраненного dataset-а по JSON пути (AJAX)."""

    # Допуск только POST-запроса для extraction API.
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Используйте POST."}, status=405)

    # Получение ключевых параметров extraction запроса.
    dataset_id = request.POST.get("dataset_id")
    json_path = (request.POST.get("json_path") or "").strip()
    expected_type = (request.POST.get("expected_type") or "string").strip()

    # Поиск dataset-а по id и базовая проверка существования.
    dataset = SavedDataset.objects.filter(id=dataset_id).first()
    if dataset is None:
        return JsonResponse({"ok": False, "error": "Набор данных не найден."}, status=404)

    try:
        # Извлечение значений по JSON пути.
        values = extract_values_by_path(dataset.raw_payload, json_path)
        # Валидация/нормализация к ожидаемому типу.
        normalized_values = ensure_expected_type(values, expected_type)
    except ExtractionError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)

    # Успешный ответ extraction API с массивом значений.
    return JsonResponse({"ok": True, "values": normalized_values})
