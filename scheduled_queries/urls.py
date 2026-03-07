"""URL routes for scheduled queries app."""

# Импорт path для объявления URL-маршрутов Django приложения.
from django.urls import path

# Импорт views приложения расписаний.
from scheduled_queries import views

# Namespace приложения для reverse URL.
app_name = "scheduled_queries"

# Инициализация маршрутов регулярных запросов.
urlpatterns = [
    path("", views.scheduled_query_list_view, name="list"),
    path("create/", views.scheduled_query_create_view, name="create"),
    path("<int:scheduled_query_id>/toggle/", views.scheduled_query_toggle_view, name="toggle"),
    path("<int:scheduled_query_id>/delete/", views.scheduled_query_delete_view, name="delete"),
]
