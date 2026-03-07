"""URL routes for OpenDota monitoring app."""

# Импорт path для объявления URL-маршрутов приложения.
from django.urls import path

# Импорт view функции панели мониторинга API usage.
from opendota_api.views import usage_dashboard_view

# Инициализация namespace приложения для reverse URL.
app_name = "opendota_api"

# Инициализация списка маршрутов мониторинга OpenDota.
urlpatterns = [
    path("usage/", usage_dashboard_view, name="usage_dashboard"),
]
