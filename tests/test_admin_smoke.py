"""Smoke tests for critical Django admin pages."""

# Импорт get_user_model для создания суперпользователя в тестах.
from django.contrib.auth import get_user_model
# Импорт reverse для построения URL административных changelist страниц.
from django.urls import reverse

# Импорт pytest для db mark.
import pytest


@pytest.mark.django_db
def test_admin_changelists_are_accessible(admin_client):
    """Проверяет доступность ключевых changelist страниц админки."""

    # Инициализация списка критичных admin URL для smoke-проверки.
    admin_urls = [
        reverse("admin:opendota_api_apiendpointmetadata_changelist"),
        reverse("admin:query_builder_querytemplate_changelist"),
        reverse("admin:saved_data_saveddataset_changelist"),
        reverse("admin:scheduled_queries_scheduledquery_changelist"),
    ]

    # Проверка 200 OK для каждой критичной страницы админки.
    for url in admin_urls:
        response = admin_client.get(url)
        assert response.status_code == 200


@pytest.fixture
def admin_client(client):
    """Создает и авторизует суперпользователя для тестов admin интерфейса.

    Args:
        client: Django test client fixture.

    Returns:
        Client: Авторизованный клиент суперпользователя.
    """

    # Создание суперпользователя для доступа в /admin.
    user_model = get_user_model()
    user_model.objects.create_superuser(username="admin", email="admin@example.com", password="adminpass")

    # Авторизация пользователя в тестовом клиенте.
    client.login(username="admin", password="adminpass")
    return client
