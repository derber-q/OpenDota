"""URL routes for saved datasets app."""

# Импорт path для описания маршрутов приложения.
from django.urls import path

# Импорт views для списка/деталей/сохранения/извлечения.
from saved_data import views

# Namespace приложения для reverse URL.
app_name = "saved_data"

# Инициализация URL-маршрутов saved_data.
urlpatterns = [
    path("", views.dataset_list_view, name="list"),
    path("<int:dataset_id>/", views.dataset_detail_view, name="detail"),
    path("save-from-execution/<int:execution_id>/", views.save_from_execution_view, name="save_from_execution"),
    path("extract-values/", views.extract_values_view, name="extract_values"),
]
