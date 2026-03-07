"""Smoke tests for Docker containerization configuration files."""

# Импорт Path для чтения Docker конфигурации из файловой системы проекта.
from pathlib import Path


def test_dockerfile_contains_required_base_configuration():
    """Проверяет базовую конфигурацию Dockerfile для Django контейнера."""

    # Инициализация пути к Dockerfile в корне проекта.
    dockerfile_path = Path("Dockerfile")
    # Чтение содержимого Dockerfile для последующей валидации.
    dockerfile_content = dockerfile_path.read_text(encoding="utf-8")

    assert "FROM python:3.12-slim" in dockerfile_content
    assert "WORKDIR /app" in dockerfile_content
    assert "COPY requirements.txt /app/requirements.txt" in dockerfile_content


def test_docker_compose_contains_required_services():
    """Проверяет, что docker-compose содержит обязательные сервисы проекта."""

    # Инициализация пути к docker-compose файлу.
    compose_path = Path("docker-compose.yml")
    # Чтение YAML как текстового контракта инфраструктуры.
    compose_content = compose_path.read_text(encoding="utf-8")

    assert "\n  db:\n" in compose_content
    assert "\n  redis:\n" in compose_content
    assert "\n  init:\n" in compose_content
    assert "\n  web:\n" in compose_content
    assert "\n  worker:\n" in compose_content
    assert "\n  beat:\n" in compose_content
    assert "service_completed_successfully" in compose_content
    assert "command: sh docker/init.sh" in compose_content


def test_env_example_contains_docker_startup_variables():
    """Проверяет наличие ключевых env переменных для docker-старта."""

    # Инициализация пути к шаблону переменных окружения.
    env_example_path = Path(".env.example")
    # Чтение содержимого .env.example для контрактной проверки переменных.
    env_example_content = env_example_path.read_text(encoding="utf-8")

    assert "POSTGRES_DB=" in env_example_content
    assert "POSTGRES_USER=" in env_example_content
    assert "POSTGRES_PASSWORD=" in env_example_content
    assert "SYNC_METADATA_ON_STARTUP=" in env_example_content
