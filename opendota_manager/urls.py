"""Root URL configuration for the project."""

# Импорт admin для подключения административного интерфейса.
from django.contrib import admin
# Импорт include/path для декларации маршрутов приложения.
from django.urls import include, path
# Импорт RedirectView для редиректа с корня на генератор запросов.
from django.views.generic import RedirectView

# Инициализация списка URL-маршрутов всего проекта.
urlpatterns = [
    # Административная панель Django.
    path("admin/", admin.site.urls),
    # Приложение генератора запросов.
    path("query-builder/", include("query_builder.urls")),
    # Приложение сохраненных данных.
    path("saved-data/", include("saved_data.urls")),
    # Приложение регулярных автоматических запросов.
    path("scheduled-queries/", include("scheduled_queries.urls")),
    # Мониторинг и метаданные OpenDota API.
    path("opendota-api/", include("opendota_api.urls")),
    # Корневой маршрут ведет на главный экран конструктора.
    path("", RedirectView.as_view(pattern_name="query_builder:builder", permanent=False)),
]

