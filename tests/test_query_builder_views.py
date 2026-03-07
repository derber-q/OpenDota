"""Integration tests for query builder web views and workflows."""

# Импорт reverse для построения URL маршрутов query_builder приложения.
from django.urls import reverse

# Импорт pytest для Django DB mark и monkeypatch usage.
import pytest

# Импорт модели параметров для точного задания location/type в тестах.
from opendota_api.models import ApiParameterMetadata
# Импорт модель QueryExecution для проверок созданных записей.
from query_builder.models import QueryExecution

# Импорт фабрик endpoint/parameters/execution.
from tests.factories import ApiEndpointFactory, ApiParameterFactory, QueryExecutionFactory


@pytest.mark.django_db
def test_preview_view_returns_preview_url_for_valid_payload(client):
    """Проверяет успешный preview при валидном наборе параметров."""

    # Подготовка endpoint-а и обязательного path параметра.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_preview_ok")
    account_id = ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )

    # Выполнение preview POST запроса.
    response = client.post(
        reverse("query_builder:preview"),
        data={
            "endpoint_id": endpoint.id,
            f"param_{account_id.id}": "777",
        },
    )

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert "/players/777/matches" in response.json()["preview_url"]


@pytest.mark.django_db
def test_preview_view_returns_validation_errors(client):
    """Проверяет ошибку preview при отсутствии обязательного path параметра."""

    # Подготовка endpoint-а с обязательным path параметром.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_preview_error")
    required_param = ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )

    # Выполнение preview POST без обязательного поля.
    response = client.post(reverse("query_builder:preview"), data={"endpoint_id": endpoint.id})

    assert response.status_code == 400
    assert response.json()["ok"] is False
    assert f"param_{required_param.id}" in response.json()["errors"]


@pytest.mark.django_db
def test_execute_view_redirects_with_execution_id(client, monkeypatch):
    """Проверяет execute workflow с редиректом на builder+execution."""

    # Подготовка endpoint-а и обязательного path параметра.
    endpoint = ApiEndpointFactory(path="/players/{account_id}/matches", operation_id="op_execute")
    account_id = ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )

    # Подготовка заранее созданной записи execution как результата mock исполнения.
    fake_execution = QueryExecutionFactory(endpoint=endpoint, execution_type=QueryExecution.EXECUTION_TYPE_MANUAL)

    # Подмена реального network вызова на возврат фиктивного execution.
    from query_builder import views as query_builder_views

    monkeypatch.setattr(query_builder_views.query_execution_service, "execute", lambda **kwargs: fake_execution)

    # Выполнение POST запроса execute endpoint-а.
    response = client.post(
        reverse("query_builder:execute"),
        data={
            "endpoint_id": endpoint.id,
            f"param_{account_id.id}": "42",
        },
    )

    assert response.status_code == 302
    assert f"execution={fake_execution.id}" in response.url


@pytest.mark.django_db
def test_builder_view_renders_argument_inputs_after_endpoint_selection(client):
    """Проверяет, что после выбора endpoint в секции аргументов появляются поля ввода."""

    # Подготовка endpoint-а с path и query параметрами.
    endpoint = ApiEndpointFactory(
        path="/players/{account_id}/matches",
        operation_id="op_builder_args",
        description_ru="Матчи выбранного игрока с расширенной статистикой",
    )
    path_parameter = ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
    )
    query_parameter = ApiParameterFactory(
        endpoint=endpoint,
        name="limit",
        location=ApiParameterMetadata.LOCATION_QUERY,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=False,
    )

    # Открытие конструктора с выбранным endpoint.
    response = client.get(reverse("query_builder:builder"), data={"endpoint": endpoint.id})

    assert response.status_code == 200
    page_html = response.content.decode("utf-8")
    # Проверка, что в HTML реально отрисованы input поля аргументов.
    assert f'name="param_{path_parameter.id}"' in page_html
    assert f'name="param_{query_parameter.id}"' in page_html
    # Проверка, что в панели аргументов отображается описание выбранного endpoint-а.
    assert "Матчи выбранного игрока с расширенной статистикой" in page_html


@pytest.mark.django_db
def test_builder_endpoint_options_include_short_russian_descriptions(client):
    """Проверяет, что в выпадающем списке endpoint-ов option содержит короткое RU описание."""

    # Подготовка endpoint-а с уникальным описанием для проверки label option.
    endpoint = ApiEndpointFactory(
        path="/heroes",
        operation_id="op_builder_option_description",
        description_ru="Справочник всех героев Dota 2",
    )

    # Открытие конструктора без выбранного endpoint-а.
    response = client.get(reverse("query_builder:builder"))

    assert response.status_code == 200
    page_html = response.content.decode("utf-8")
    # Проверка, что option содержит метод, путь и краткое описание.
    assert f"GET {endpoint.path} — {endpoint.description_ru}" in page_html


@pytest.mark.django_db
def test_builder_endpoint_option_uses_russian_fallback_for_non_localized_metadata(client):
    """Проверяет RU описание из operation-каталога при техническом EN тексте metadata."""

    # Подготовка endpoint-а с operation_id из официальной схемы и EN summary.
    endpoint = ApiEndpointFactory(
        path="/players/{account_id}/matches",
        operation_id="get_players_by_account_id_select_matches",
        description_ru="Player matches by filters",
        summary="Player matches by filters",
    )

    # Открытие конструктора без выбранного endpoint-а.
    response = client.get(reverse("query_builder:builder"))

    assert response.status_code == 200
    page_html = response.content.decode("utf-8")
    # Проверка, что dropdown показывает человеко-понятное RU описание endpoint-а.
    assert f"GET {endpoint.path} — История матчей игрока с возможностью фильтрации." in page_html


@pytest.mark.django_db
def test_builder_view_renders_human_friendly_parameter_descriptions(client):
    """Проверяет, что в builder UI параметры отображаются с человеко-понятными RU описаниями."""

    # Подготовка endpoint-а и параметров с техническими EN metadata текстами.
    endpoint = ApiEndpointFactory(
        path="/players/{account_id}/matches",
        operation_id="get_players_by_account_id_select_matches",
    )
    ApiParameterFactory(
        endpoint=endpoint,
        name="account_id",
        location=ApiParameterMetadata.LOCATION_PATH,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        required=True,
        description_ru="Steam32 account ID",
        description="Steam32 account ID",
    )
    ApiParameterFactory(
        endpoint=endpoint,
        name="limit",
        location=ApiParameterMetadata.LOCATION_QUERY,
        data_type=ApiParameterMetadata.TYPE_INTEGER,
        description_ru="Number of matches to limit to",
        description="Number of matches to limit to",
    )

    # Открытие builder страницы для выбранного endpoint-а.
    response = client.get(reverse("query_builder:builder"), data={"endpoint": endpoint.id})

    assert response.status_code == 200
    page_html = response.content.decode("utf-8")
    # Проверка человеко-понятных описаний для path и query параметров.
    assert "ID аккаунта игрока в формате Steam32." in page_html
    assert "Максимальное количество записей в ответе." in page_html
