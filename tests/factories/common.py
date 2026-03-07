"""Factory Boy factories for project models used in pytest suite."""

# Импорт datetime/timedelta для генерации тестовых дат запуска.
from datetime import timedelta

# Импорт factory для declarative создания ORM объектов в тестах.
import factory
# Импорт timezone для timezone-aware тестовых datetime значений.
from django.utils import timezone

# Импорт моделей OpenDota metadata и usage.
from opendota_api.models import ApiEndpointMetadata, ApiParameterConstraint, ApiParameterMetadata, ApiUsageLog
# Импорт моделей query builder.
from query_builder.models import QueryExecution, QueryImportMapping, QueryTemplate
# Импорт модели сохраненных наборов данных.
from saved_data.models import SavedDataset
# Импорт моделей расписаний и логов.
from scheduled_queries.models import ScheduledQuery, ScheduledQueryExecutionLog


class ApiEndpointFactory(factory.django.DjangoModelFactory):
    """Фабрика endpoint метаданных OpenDota."""

    class Meta:
        """Мета-настройки factory."""

        model = ApiEndpointMetadata

    method = "GET"
    path = factory.Sequence(lambda n: f"/players/{{account_id}}/matches-{n}")
    operation_id = factory.Sequence(lambda n: f"get_players_account_id_matches_{n}")
    summary = "Player matches"
    description = "Player matches description"
    description_ru = "Матчи игрока"
    tags = ["players"]
    response_schema = {}
    raw_operation = {}
    is_active = True
    is_deprecated = False


class ApiParameterFactory(factory.django.DjangoModelFactory):
    """Фабрика параметров endpoint-а OpenDota."""

    class Meta:
        """Мета-настройки factory."""

        model = ApiParameterMetadata

    endpoint = factory.SubFactory(ApiEndpointFactory)
    name = factory.Sequence(lambda n: f"param_{n}")
    slug = factory.LazyAttribute(lambda obj: obj.name)
    location = ApiParameterMetadata.LOCATION_QUERY
    description = "Parameter description"
    description_ru = "Описание параметра"
    required = False
    data_type = ApiParameterMetadata.TYPE_STRING
    item_type = ""
    data_format = ""
    enum_values = []
    default_value = None
    example_value = None
    allow_multiple = False
    is_nullable = False
    schema_raw = {}
    position = 0


class ApiParameterConstraintFactory(factory.django.DjangoModelFactory):
    """Фабрика ограничений параметров endpoint-а."""

    class Meta:
        """Мета-настройки factory."""

        model = ApiParameterConstraint

    endpoint = factory.SubFactory(ApiEndpointFactory)
    source_parameter = factory.SubFactory(ApiParameterFactory, endpoint=factory.SelfAttribute("..endpoint"))
    target_parameter = factory.SubFactory(ApiParameterFactory, endpoint=factory.SelfAttribute("..endpoint"))
    relation_type = ApiParameterConstraint.RELATION_CONFLICTS
    source_values = []
    message_ru = "Параметры конфликтуют"
    metadata = {}


class QueryTemplateFactory(factory.django.DjangoModelFactory):
    """Фабрика шаблонов запросов."""

    class Meta:
        """Мета-настройки factory."""

        model = QueryTemplate

    name = factory.Sequence(lambda n: f"Template {n}")
    description = "Template description"
    endpoint = factory.SubFactory(ApiEndpointFactory)
    path_params = {}
    query_params = {}
    preview_url = factory.LazyAttribute(lambda obj: f"https://api.opendota.com/api{obj.endpoint.path}")
    is_favorite = True


class ScheduledQueryFactory(factory.django.DjangoModelFactory):
    """Фабрика регулярных запросов."""

    class Meta:
        """Мета-настройки factory."""

        model = ScheduledQuery

    name = factory.Sequence(lambda n: f"Scheduled {n}")
    description = "Scheduled description"
    is_active = True
    schedule_type = ScheduledQuery.SCHEDULE_INTERVAL
    interval_value = 5
    interval_unit = ScheduledQuery.INTERVAL_MINUTES
    cron_expression = ""
    source_type = ScheduledQuery.SOURCE_TEMPLATE
    query_template = factory.SubFactory(QueryTemplateFactory)
    manual_query_url = ""
    endpoint = factory.LazyAttribute(lambda obj: obj.query_template.endpoint)
    path_params = {}
    query_params = {}
    last_run_at = None
    next_run_at = factory.LazyFunction(lambda: timezone.now() + timedelta(minutes=5))
    last_error = ""


class QueryExecutionFactory(factory.django.DjangoModelFactory):
    """Фабрика фактов выполнения запросов."""

    class Meta:
        """Мета-настройки factory."""

        model = QueryExecution

    endpoint = factory.SubFactory(ApiEndpointFactory)
    execution_type = QueryExecution.EXECUTION_TYPE_MANUAL
    query_template = None
    scheduled_query = None
    request_method = "GET"
    request_path = factory.LazyAttribute(lambda obj: obj.endpoint.path)
    final_url = factory.LazyAttribute(lambda obj: f"https://api.opendota.com/api{obj.endpoint.path}")
    path_params = {}
    query_params = {}
    response_status = 200
    response_time_ms = 200
    is_success = True
    error_message = ""
    response_body = {"ok": True}
    response_headers = {}


class SavedDatasetFactory(factory.django.DjangoModelFactory):
    """Фабрика сохраненных наборов данных."""

    class Meta:
        """Мета-настройки factory."""

        model = SavedDataset

    name = factory.Sequence(lambda n: f"Dataset {n}")
    description = "Dataset description"
    execution = factory.SubFactory(QueryExecutionFactory)
    source_type = SavedDataset.SOURCE_MANUAL
    query_text = factory.LazyAttribute(lambda obj: obj.execution.final_url)
    raw_payload = {"items": [{"id": 1}]}
    metadata = {}


class QueryImportMappingFactory(factory.django.DjangoModelFactory):
    """Фабрика правил импорта параметров из dataset-ов."""

    class Meta:
        """Мета-настройки factory."""

        model = QueryImportMapping

    name = factory.Sequence(lambda n: f"Mapping {n}")
    endpoint = factory.SubFactory(ApiEndpointFactory)
    target_parameter_name = "account_id"
    source_dataset = factory.SubFactory(SavedDatasetFactory)
    json_path = "items[*].id"
    description = "Mapping description"


class ScheduledQueryExecutionLogFactory(factory.django.DjangoModelFactory):
    """Фабрика логов запусков расписаний."""

    class Meta:
        """Мета-настройки factory."""

        model = ScheduledQueryExecutionLog

    scheduled_query = factory.SubFactory(ScheduledQueryFactory)
    planned_for = factory.LazyFunction(timezone.now)
    started_at = factory.LazyFunction(timezone.now)
    finished_at = factory.LazyFunction(timezone.now)
    status = ScheduledQueryExecutionLog.STATUS_SUCCESS
    query_execution = factory.SubFactory(QueryExecutionFactory)
    error_message = ""


class ApiUsageLogFactory(factory.django.DjangoModelFactory):
    """Фабрика usage-логов OpenDota API."""

    class Meta:
        """Мета-настройки factory."""

        model = ApiUsageLog

    run_type = ApiUsageLog.RUN_TYPE_MANUAL
    endpoint = factory.SubFactory(ApiEndpointFactory)
    request_url = factory.LazyAttribute(lambda obj: f"https://api.opendota.com/api{obj.endpoint.path}")
    http_method = "GET"
    query_params = {}
    used_api_key = False
    response_status = 200
    duration_ms = 120
    success = True
    error_message = ""
    rate_limit_remaining_minute = 59
    rate_limit_remaining_day = 2999
    rate_limit_payload = {
        "X-Rate-Limit-Remaining-Minute": "59",
        "X-Rate-Limit-Remaining-Day": "2999",
    }
