"""Integration tests for saved_data web views."""

# Импорт reverse для построения URL по namespace:name.
from django.urls import reverse

# Импорт pytest для тестовых меток Django DB.
import pytest

# Импорт фабрик тестовых моделей dataset/execution.
from tests.factories import SavedDatasetFactory


@pytest.mark.django_db
def test_saved_data_list_view_renders_dataset_table(client):
    """Проверяет рендер списка сохраненных dataset-ов."""

    # Создание тестового dataset для отображения в таблице списка.
    dataset = SavedDatasetFactory(name="Матчи игрока")

    # Выполнение GET запроса к списку saved datasets.
    response = client.get(reverse("saved_data:list"))

    assert response.status_code == 200
    assert "Матчи игрока" in response.content.decode("utf-8")
    assert dataset.query_text in response.content.decode("utf-8")


@pytest.mark.django_db
def test_saved_data_detail_view_shows_object_sections(client):
    """Проверяет detail viewer в объектном режиме для dict payload."""

    # Создание dataset-а с dict payload для секционного отображения.
    dataset = SavedDatasetFactory(raw_payload={"a": 1, "nested": {"b": 2}})

    # Выполнение GET запроса на detail страницу dataset-а.
    response = client.get(reverse("saved_data:detail", kwargs={"dataset_id": dataset.id}))

    assert response.status_code == 200
    page_html = response.content.decode("utf-8")
    assert "Секционный просмотр" in page_html
    assert "Корневой объект" in page_html


@pytest.mark.django_db
def test_extract_values_view_returns_json_values(client):
    """Проверяет API извлечения значений из сохраненного dataset-а."""

    # Создание dataset-а со структурой массива игроков.
    dataset = SavedDatasetFactory(raw_payload={"players": [{"account_id": 10}, {"account_id": 11}]})

    # Вызов extraction endpoint-а для path players[*].account_id.
    response = client.post(
        reverse("saved_data:extract_values"),
        data={
            "dataset_id": dataset.id,
            "json_path": "players[*].account_id",
            "expected_type": "integer",
        },
    )

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["values"] == [10, 11]
