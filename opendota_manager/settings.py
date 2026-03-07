"""Django settings for opendota_manager project."""

# Импорт pathlib для безопасной работы с файловыми путями проекта.
from pathlib import Path
# Импорт sys для определения тестового режима запуска через pytest.
import sys

# Импорт environ для загрузки и типизации переменных окружения из .env.
import environ

# Инициализация базовой директории проекта для построения абсолютных путей.
BASE_DIR = Path(__file__).resolve().parent.parent

# Инициализация окружения с типизацией и значениями по умолчанию.
env = environ.Env(
    DEBUG=(bool, True),
    SECRET_KEY=(str, "unsafe-local-secret-key"),
    ALLOWED_HOSTS=(list, ["127.0.0.1", "localhost"]),
    CSRF_TRUSTED_ORIGINS=(list, []),
    DATABASE_URL=(str, "postgres://postgres:postgres@localhost:5432/opendota_manager"),
    REDIS_URL=(str, "redis://localhost:6379/0"),
    TIME_ZONE=(str, "Europe/Moscow"),
    OPENDOTA_API_BASE_URL=(str, "https://api.opendota.com/api"),
    OPENDOTA_API_KEY=(str, ""),
    OPENDOTA_HTTP_TIMEOUT=(int, 25),
    OPENDOTA_HTTP_RETRIES=(int, 3),
    CELERY_BROKER_URL=(str, "redis://localhost:6379/1"),
    CELERY_RESULT_BACKEND=(str, "redis://localhost:6379/2"),
    API_USAGE_DERIVED_DAILY_WINDOW_HOURS=(int, 24),
)

# Загрузка .env файла, если он присутствует в корне проекта.
env.read_env(BASE_DIR / ".env")

# Инициализация базовых параметров безопасности/режима работы.
DEBUG = env("DEBUG")
SECRET_KEY = env("SECRET_KEY")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS")

# Инициализация списка приложений Django и доменных приложений проекта.
INSTALLED_APPS = [
    # Базовые приложения Django для админки, аутентификации, сессий и статики.
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Доменное приложение с общими компонентами и инфраструктурой UI.
    "core",
    # Доменное приложение интеграции с OpenDota API и метаданными.
    "opendota_api",
    # Доменное приложение для генератора и выполнения запросов.
    "query_builder",
    # Доменное приложение для хранения и чтения сохраненных данных.
    "saved_data",
    # Доменное приложение для планировщика периодических запросов.
    "scheduled_queries",
]

# Инициализация цепочки middleware для безопасности, сессий, CSRF и сообщений.
MIDDLEWARE = [
    # Защита и базовые security-заголовки.
    "django.middleware.security.SecurityMiddleware",
    # Слой управления сессиями пользователя.
    "django.contrib.sessions.middleware.SessionMiddleware",
    # Поддержка локали и форматирования по выбранному языку.
    "django.middleware.locale.LocaleMiddleware",
    # Общие HTTP middleware (ETag, APPEND_SLASH и т.д.).
    "django.middleware.common.CommonMiddleware",
    # Проверка CSRF токенов для форм и POST-запросов.
    "django.middleware.csrf.CsrfViewMiddleware",
    # Привязка пользователя к текущему запросу.
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Поддержка flash-сообщений.
    "django.contrib.messages.middleware.MessageMiddleware",
    # Защита от clickjacking.
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# Инициализация корневого URL-конфига проекта.
ROOT_URLCONF = "opendota_manager.urls"

# Инициализация конфигурации шаблонов с единым базовым каталогом templates.
TEMPLATES = [
    {
        # Выбор шаблонизатора Django Templates.
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Подключение глобальной директории шаблонов.
        "DIRS": [BASE_DIR / "templates"],
        # Разрешение app templates внутри каждого приложения.
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                # Базовые context processors Django.
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # Кастомный context processor с данными верхней панели.
                "core.context_processors.navigation.navbar_context",
            ],
        },
    }
]

# Инициализация WSGI приложения для production web servers.
WSGI_APPLICATION = "opendota_manager.wsgi.application"

# Определение запуска в pytest для безопасного fallback на SQLite в CI/локальных тестах.
IS_PYTEST = any("pytest" in arg.lower() for arg in sys.argv)

# Инициализация подключения к БД: PostgreSQL по умолчанию, SQLite в pytest-режиме.
if IS_PYTEST:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "test_db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": env.db("DATABASE_URL"),
    }

# Инициализация базовых валидаторов паролей Django.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Инициализация языковых и временных настроек проекта.
LANGUAGE_CODE = "ru-ru"
TIME_ZONE = env("TIME_ZONE")
USE_I18N = True
USE_TZ = True

# Инициализация параметров хранения и отдачи статики.
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

# Инициализация значения PK по умолчанию для всех новых моделей.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Инициализация Redis-кеша для ускорения часто используемых вычислений.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL"),
        "TIMEOUT": 60 * 5,
    }
}

# Инициализация сессий с хранением в БД для предсказуемого поведения.
SESSION_ENGINE = "django.contrib.sessions.backends.db"

# Инициализация параметров Celery для фоновых задач и beat-планировщика.
CELERY_BROKER_URL = env("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    # Периодическая задача проверки и запуска расписаний каждые 60 секунд.
    "dispatch-due-scheduled-queries": {
        "task": "scheduled_queries.tasks.dispatch_due_scheduled_queries",
        "schedule": 60.0,
    },
}

# Инициализация параметров HTTP-клиента OpenDota.
OPENDOTA_API_BASE_URL = env("OPENDOTA_API_BASE_URL")
OPENDOTA_API_KEY = env("OPENDOTA_API_KEY")
OPENDOTA_HTTP_TIMEOUT = env.int("OPENDOTA_HTTP_TIMEOUT")
OPENDOTA_HTTP_RETRIES = env.int("OPENDOTA_HTTP_RETRIES")

# Инициализация окна для производной дневной метрики usage-лимитов.
API_USAGE_DERIVED_DAILY_WINDOW_HOURS = env.int("API_USAGE_DERIVED_DAILY_WINDOW_HOURS")

# Инициализация единых настроек логирования приложения.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(asctime)s %(levelname)s [%(name)s] %(message)s",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        }
    },
    "loggers": {
        # Логгер доменного кода проекта.
        "": {
            "handlers": ["console"],
            "level": "INFO",
        },
    },
}

