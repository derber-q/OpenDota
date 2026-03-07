"""Views for managing scheduled automated OpenDota queries."""

# Импорт messages для пользовательских уведомлений о создании/изменении расписаний.
from django.contrib import messages
# Импорт get_object_or_404/redirect/render для стандартного workflow Django view.
from django.shortcuts import get_object_or_404, redirect, render
# Импорт timezone для пересчета next_run_at при активации расписания.
from django.utils import timezone

# Импорт формы создания/редактирования расписаний.
from scheduled_queries.forms import ScheduledQueryForm
# Импорт моделей расписаний и журнала запусков.
from scheduled_queries.models import ScheduledQuery, ScheduledQueryExecutionLog


def scheduled_query_list_view(request):
    """Показывает список расписаний, форму создания и последние логи запусков.

    Args:
        request: Текущий HTTP-запрос пользователя.

    Returns:
        HttpResponse: HTML страница управления регулярными запросами.
    """

    # Инициализация queryset активных/неактивных расписаний для таблицы экрана.
    scheduled_queries = ScheduledQuery.objects.select_related("query_template", "endpoint").order_by("next_run_at", "name")
    # Инициализация queryset последних записей журнала запусков.
    recent_logs = ScheduledQueryExecutionLog.objects.select_related(
        "scheduled_query", "query_execution"
    ).order_by("-planned_for")[:50]

    # Инициализация пустой формы создания расписания.
    create_form = ScheduledQueryForm()

    # Формирование контекста экрана регулярных запросов.
    context = {
        "scheduled_queries": scheduled_queries,
        "recent_logs": recent_logs,
        "create_form": create_form,
    }
    return render(request, "scheduled_queries/list.html", context)


def scheduled_query_create_view(request):
    """Создает новое расписание автоматического запроса."""

    # Допуск только POST-запроса на создание записи.
    if request.method != "POST":
        return redirect("scheduled_queries:list")

    # Инициализация формы расписания данными POST запроса.
    form = ScheduledQueryForm(request.POST)
    if form.is_valid():
        # Сохранение нового расписания через form.save().
        scheduled_query = form.save(commit=True)
        messages.success(request, f"Регулярный запрос `{scheduled_query.name}` создан.")
        return redirect("scheduled_queries:list")

    # При ошибке формы отображаем список с этой же формой и ошибками.
    scheduled_queries = ScheduledQuery.objects.select_related("query_template", "endpoint").order_by("next_run_at", "name")
    recent_logs = ScheduledQueryExecutionLog.objects.select_related(
        "scheduled_query", "query_execution"
    ).order_by("-planned_for")[:50]
    context = {
        "scheduled_queries": scheduled_queries,
        "recent_logs": recent_logs,
        "create_form": form,
    }
    return render(request, "scheduled_queries/list.html", context)


def scheduled_query_toggle_view(request, scheduled_query_id: int):
    """Переключает активность расписания и пересчитывает next_run_at при включении."""

    # Допуск только POST-запроса для изменения состояния.
    if request.method != "POST":
        return redirect("scheduled_queries:list")

    # Поиск расписания по id.
    scheduled_query = get_object_or_404(ScheduledQuery, id=scheduled_query_id)

    # Переключение флага активности расписания.
    scheduled_query.is_active = not scheduled_query.is_active

    # При повторной активации пересчитываем ближайший запуск.
    if scheduled_query.is_active:
        scheduled_query.next_run_at = scheduled_query.calculate_next_run(reference_time=timezone.now())

    scheduled_query.save(update_fields=["is_active", "next_run_at", "updated_at"])

    # Сообщение пользователю о новом состоянии расписания.
    status_label = "активирован" if scheduled_query.is_active else "деактивирован"
    messages.info(request, f"Регулярный запрос `{scheduled_query.name}` {status_label}.")
    return redirect("scheduled_queries:list")


def scheduled_query_delete_view(request, scheduled_query_id: int):
    """Удаляет расписание автоматического запроса."""

    # Допуск только POST-запроса на удаление.
    if request.method != "POST":
        return redirect("scheduled_queries:list")

    # Поиск записи расписания и удаление.
    scheduled_query = get_object_or_404(ScheduledQuery, id=scheduled_query_id)
    scheduled_query_name = scheduled_query.name
    scheduled_query.delete()

    # Уведомление пользователя об удалении расписания.
    messages.info(request, f"Регулярный запрос `{scheduled_query_name}` удален.")
    return redirect("scheduled_queries:list")
