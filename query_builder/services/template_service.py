"""Service methods for query template CRUD operations."""

# Импорт QueryTemplate модели для создания/обновления шаблонов.
from query_builder.models import QueryTemplate
# Импорт ValidatedQuery для сохранения нормализованных параметров в шаблон.
from query_builder.services.query_validation import ValidatedQuery


class QueryTemplateService:
    """Сервис для работы с избранными шаблонами запросов."""

    def save_template(
        self,
        *,
        validated_query: ValidatedQuery,
        name: str,
        description: str,
        is_favorite: bool,
    ) -> QueryTemplate:
        """Сохраняет новый шаблон запроса из validated query.

        Args:
            validated_query: Провалидированный запрос с endpoint и параметрами.
            name: Пользовательское имя шаблона.
            description: Пользовательское описание шаблона.
            is_favorite: Флаг избранного шаблона.

        Returns:
            QueryTemplate: Созданная запись шаблона.
        """

        # Инициализация новой записи шаблона запроса.
        template = QueryTemplate.objects.create(
            endpoint=validated_query.endpoint,
            name=name,
            description=description,
            path_params=validated_query.path_params,
            query_params=validated_query.query_params,
            preview_url=validated_query.preview_url,
            is_favorite=is_favorite,
        )
        return template
