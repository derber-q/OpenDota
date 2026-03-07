"""URL routes for query builder application."""

# Импорт path для описания маршрутов Django приложения.
from django.urls import path

# Импорт views query builder доменного приложения.
from query_builder import views

# Namespace приложения для reverse() и {% url %}.
app_name = "query_builder"

# Инициализация маршрутов конструктора запросов.
urlpatterns = [
    path("", views.builder_view, name="builder"),
    path("preview/", views.preview_view, name="preview"),
    path("execute/", views.execute_view, name="execute"),
    path("save-template/", views.save_template_view, name="save_template"),
    path("template/<int:template_id>/remove/", views.remove_template_view, name="remove_template"),
    path("template/<int:template_id>/apply/", views.apply_template_view, name="apply_template"),
    path("execution-result/", views.execution_result_partial_view, name="execution_result_partial"),
]
