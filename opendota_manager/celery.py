"""Celery application bootstrap for Django project."""

# Импорт os для установки переменной окружения Django settings module.
import os

# Импорт Celery для запуска фоновых задач и beat расписания.
from celery import Celery

# Инициализация переменной окружения с путем к Django settings.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "opendota_manager.settings")

# Инициализация экземпляра Celery приложения с именем проекта.
app = Celery("opendota_manager")

# Загрузка Celery конфигурации из Django settings с префиксом CELERY_.
app.config_from_object("django.conf:settings", namespace="CELERY")

# Автоматическое обнаружение tasks.py во всех INSTALLED_APPS.
app.autodiscover_tasks()

