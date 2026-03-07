"""Template helpers for query builder pages."""

# Импорт template для регистрации пользовательских фильтров в Django templates.
from django import template

# Инициализация реестра template tags для текущего приложения.
register = template.Library()


@register.filter
def get_item(mapping, key):
    """Возвращает элемент словаря по ключу в Django template.

    Args:
        mapping: Словарь или dict-подобный объект.
        key: Ключ словаря.

    Returns:
        Any: Значение по ключу или None.
    """

    # Безопасный доступ к словарю из шаблона.
    if isinstance(mapping, dict):
        return mapping.get(key)
    return None
