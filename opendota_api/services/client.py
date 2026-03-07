"""HTTP client for safe communication with OpenDota API."""

# Импорт logging для технического логирования ошибок и диагностических событий.
import logging
# Импорт time для измерения длительности внешнего HTTP-запроса.
import time
# Импорт typing для явных аннотаций входных/выходных структур.
from typing import Any
# Импорт urlencode/urlparse/urlunparse для маскирования api_key в URL.
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

# Импорт settings для доступа к параметрам OpenDota API и таймаутам.
from django.conf import settings
# Импорт transaction для атомарной записи usage-логов.
from django.db import transaction
# Импорт requests как надежный HTTP-клиент.
import requests
# Импорт HTTPAdapter для подключения retry-политики к requests session.
from requests.adapters import HTTPAdapter
# Импорт Retry для безопасного автоматического повтора временных сбоев.
from urllib3.util import Retry

# Импорт моделей метаданных и usage логов.
from opendota_api.models import ApiEndpointMetadata, ApiUsageLog

# Инициализация module-level логгера.
logger = logging.getLogger(__name__)


class OpenDotaClientError(Exception):
    """Домашнее исключение клиента OpenDota API с контекстом запроса."""


class OpenDotaHttpClient:
    """HTTP-клиент OpenDota с таймаутами, retry и журналированием usage."""

    def __init__(self):
        """Инициализирует клиент и заранее подготавливает requests session."""

        # Инициализация базового URL OpenDota API из настроек проекта.
        self.base_url = settings.OPENDOTA_API_BASE_URL.rstrip("/")
        # Инициализация API key из окружения для повышенных лимитов.
        self.api_key = settings.OPENDOTA_API_KEY.strip()
        # Инициализация таймаута внешнего API запроса в секундах.
        self.timeout_seconds = settings.OPENDOTA_HTTP_TIMEOUT
        # Инициализация числа retries для transient-ошибок.
        self.retry_total = settings.OPENDOTA_HTTP_RETRIES
        # Инициализация requests session с retry-политикой и заголовками.
        self.session = self._build_session()

    def _build_session(self) -> requests.Session:
        """Создает requests session с адаптером повторов для безопасных GET запросов.

        Returns:
            requests.Session: Настроенная HTTP-сессия.
        """

        # Инициализация retry-стратегии для временных ошибок сети и API.
        retry_strategy = Retry(
            total=self.retry_total,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset(["GET"]),
            raise_on_status=False,
        )
        # Инициализация HTTPAdapter, который применяет retry-логику к HTTPS.
        http_adapter = HTTPAdapter(max_retries=retry_strategy)
        # Инициализация HTTP session для повторного использования TCP-соединений.
        session = requests.Session()
        # Подключение retry-адаптера для HTTPS и HTTP протоколов.
        session.mount("https://", http_adapter)
        session.mount("http://", http_adapter)
        # Добавление User-Agent для корректной идентификации клиентских запросов.
        session.headers.update({"User-Agent": "OpenDotaManager/1.0"})
        return session

    def request(
        self,
        *,
        path: str,
        method: str = "GET",
        path_params: dict[str, Any] | None = None,
        query_params: dict[str, Any] | None = None,
        endpoint: ApiEndpointMetadata | None = None,
        run_type: str = ApiUsageLog.RUN_TYPE_MANUAL,
    ) -> dict[str, Any]:
        """Выполняет HTTP-запрос к OpenDota API и пишет usage-лог.

        Args:
            path: Шаблон пути endpoint-а (может включать `{path_param}`).
            method: HTTP-метод запроса.
            path_params: Значения path-параметров.
            query_params: Значения query-параметров.
            endpoint: Объект endpoint метаданных для связи usage-лога.
            run_type: Тип запуска (manual/automatic/metadata_sync).

        Returns:
            dict[str, Any]: Словарь с данными ответа, URL, статусом и заголовками.

        Raises:
            OpenDotaClientError: При сетевой ошибке или неуспешном HTTP статусе.
        """

        # Инициализация нормализованных path-параметров.
        safe_path_params = path_params or {}
        # Инициализация нормализованных query-параметров.
        safe_query_params = self._normalize_query_params(query_params or {})

        # Добавление API key в query при наличии ключа в конфигурации.
        if self.api_key and "api_key" not in safe_query_params:
            safe_query_params["api_key"] = self.api_key

        # Инициализация версии query-параметров без утечки секрета api_key.
        safe_query_params_for_logs = self._mask_api_key_in_params(safe_query_params)

        # Формирование полного URL с подстановкой path-параметров.
        url = self._build_url(path=path, path_params=safe_path_params)
        # Фиксация времени старта запроса для расчета duration_ms.
        started_at = time.perf_counter()

        # Инициализация временных переменных для последующего логирования usage.
        response_status = None
        error_message = ""
        response_headers: dict[str, str] = {}
        response_payload: Any = None

        try:
            # Выполнение запроса во внешний API с заданным таймаутом.
            response = self.session.request(
                method=method.upper(),
                url=url,
                params=safe_query_params,
                timeout=self.timeout_seconds,
            )
            # Сохранение HTTP-статуса для usage-лога.
            response_status = response.status_code
            # Сохранение заголовков ответа для извлечения rate-limit данных.
            response_headers = dict(response.headers)

            # Попытка распарсить JSON payload ответа.
            try:
                response_payload = response.json()
            except ValueError:
                # Fallback на текст, если API вернул не-JSON тело.
                response_payload = {"raw": response.text}

            # Проверка HTTP-кода на успешность.
            if not (200 <= response.status_code < 300):
                # Формирование текста ошибки для пользователя и логов.
                error_message = f"OpenDota returned HTTP {response.status_code}"
                raise OpenDotaClientError(error_message)

            # Расчет длительности запроса в миллисекундах.
            duration_ms = int((time.perf_counter() - started_at) * 1000)
            # Запись usage-лога успешного запроса.
            self._log_usage(
                endpoint=endpoint,
                run_type=run_type,
                request_url=self._mask_api_key_in_url(response.url),
                http_method=method.upper(),
                query_params=safe_query_params_for_logs,
                used_api_key=bool(self.api_key),
                response_status=response_status,
                duration_ms=duration_ms,
                success=True,
                error_message="",
                response_headers=response_headers,
            )

            # Возврат нормализованной структуры ответа.
            return {
                "url": self._mask_api_key_in_url(response.url),
                "status_code": response.status_code,
                "headers": response_headers,
                "data": response_payload,
                "duration_ms": duration_ms,
            }

        except requests.RequestException as exc:
            # Формирование сообщения об исключении транспортного уровня.
            error_message = str(exc)
            # Запись технической ошибки в application log.
            logger.exception("OpenDota transport error for URL %s", url)
            # Преобразование в доменное исключение клиента.
            raise OpenDotaClientError(error_message) from exc

        except OpenDotaClientError:
            # Повторная проброска доменной ошибки после логирования в finally.
            raise

        finally:
            # Расчет длительности запроса для неуспешных сценариев.
            duration_ms = int((time.perf_counter() - started_at) * 1000)
            # Запись usage-лога для сценариев ошибки/неуспеха.
            if response_status is None or error_message:
                self._log_usage(
                    endpoint=endpoint,
                    run_type=run_type,
                    request_url=self._mask_api_key_in_url(url),
                    http_method=method.upper(),
                    query_params=safe_query_params_for_logs,
                    used_api_key=bool(self.api_key),
                    response_status=response_status,
                    duration_ms=duration_ms,
                    success=False,
                    error_message=error_message,
                    response_headers=response_headers,
                )

    def _normalize_query_params(self, query_params: dict[str, Any]) -> dict[str, Any]:
        """Нормализует query-параметры перед отправкой во внешний API.

        Args:
            query_params: Входной словарь параметров от сервисного слоя.

        Returns:
            dict[str, Any]: Очищенный словарь без пустых значений.
        """

        # Инициализация результирующего словаря нормализованных query-параметров.
        normalized: dict[str, Any] = {}
        # Последовательная нормализация всех входных параметров.
        for key, value in query_params.items():
            # Пропуск полностью пустых значений параметров.
            if value is None or value == "" or value == []:
                continue
            # Сохранение параметра как есть, requests корректно сериализует list-повторы.
            normalized[key] = value
        return normalized

    def _build_url(self, *, path: str, path_params: dict[str, Any]) -> str:
        """Собирает URL endpoint-а с подстановкой path-параметров.

        Args:
            path: URI-шаблон endpoint-а.
            path_params: Словарь значений path-переменных.

        Returns:
            str: Полный URL до OpenDota API endpoint-а.

        Raises:
            OpenDotaClientError: Если отсутствует обязательный path-параметр.
        """

        # Инициализация рабочей версии пути с удалением дублирующего `/` в начале.
        final_path = path.strip()
        # Подстановка всех path-параметров в URI-шаблон.
        for key, value in path_params.items():
            # Инициализация токена параметра в формате `{name}`.
            token = "{" + key + "}"
            final_path = final_path.replace(token, str(value))

        # Проверка, что не осталось неподставленных path-плейсхолдеров.
        if "{" in final_path or "}" in final_path:
            # Инициализация текста ошибки для пользователя/лога.
            error_message = f"Missing required path params for path `{path}`"
            raise OpenDotaClientError(error_message)

        # Инициализация итогового полного URL запроса.
        full_url = f"{self.base_url}/{final_path.lstrip('/')}"
        return full_url

    def _log_usage(
        self,
        *,
        endpoint: ApiEndpointMetadata | None,
        run_type: str,
        request_url: str,
        http_method: str,
        query_params: dict[str, Any],
        used_api_key: bool,
        response_status: int | None,
        duration_ms: int,
        success: bool,
        error_message: str,
        response_headers: dict[str, str],
    ) -> None:
        """Сохраняет usage-запись запроса к OpenDota API.

        Args:
            endpoint: Endpoint metadata, если удалось сопоставить.
            run_type: Тип запуска запроса.
            request_url: Полный URL вызова.
            http_method: HTTP-метод вызова.
            query_params: Query-параметры запроса.
            used_api_key: Флаг использования API key.
            response_status: Статус ответа OpenDota.
            duration_ms: Длительность запроса.
            success: Признак успешности.
            error_message: Текст ошибки.
            response_headers: Заголовки ответа.

        Returns:
            None: Метод делает запись в БД.
        """

        # Извлечение всех заголовков, связанных с rate-limit тематикой.
        rate_headers = {
            key: value
            for key, value in response_headers.items()
            if "rate" in key.lower() or "limit" in key.lower()
        }
        # Извлечение конкретного заголовка остатка лимита по минуте.
        minute_value = rate_headers.get("X-Rate-Limit-Remaining-Minute")
        # Извлечение конкретного заголовка остатка лимита по дню.
        day_value = rate_headers.get("X-Rate-Limit-Remaining-Day")

        # Безопасное преобразование minute лимита в int.
        minute_limit = self._to_int_or_none(minute_value)
        # Безопасное преобразование day лимита в int.
        day_limit = self._to_int_or_none(day_value)

        # Транзакционная запись usage-лога для консистентности данных.
        with transaction.atomic():
            ApiUsageLog.objects.create(
                run_type=run_type,
                endpoint=endpoint,
                request_url=request_url,
                http_method=http_method,
                query_params=query_params,
                used_api_key=used_api_key,
                response_status=response_status,
                duration_ms=duration_ms,
                success=success,
                error_message=error_message,
                rate_limit_remaining_minute=minute_limit,
                rate_limit_remaining_day=day_limit,
                rate_limit_payload=rate_headers,
            )

    def _to_int_or_none(self, raw_value: Any) -> int | None:
        """Преобразует произвольное значение в int или None.

        Args:
            raw_value: Сырой value из HTTP заголовка.

        Returns:
            int | None: Целое число или None при невозможности преобразования.
        """

        # Возврат None, если значение отсутствует.
        if raw_value is None:
            return None
        try:
            # Попытка привести строковое значение заголовка к int.
            parsed_value = int(raw_value)
            return parsed_value
        except (TypeError, ValueError):
            # Возврат None при невалидном формате заголовка.
            return None

    def _mask_api_key_in_url(self, request_url: str) -> str:
        """Маскирует значение api_key в URL строке для безопасного хранения/показа.

        Args:
            request_url: Исходный URL запроса.

        Returns:
            str: URL с замаскированным api_key.
        """

        # Разбор URL на компоненты для безопасной модификации query string.
        parsed = urlparse(request_url)
        # Парсинг query-параметров исходного URL.
        query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
        # Маскирование значения api_key без изменения остальных параметров.
        safe_query_pairs = [
            (key, "***" if key == "api_key" else value)
            for key, value in query_pairs
        ]
        # Сборка безопасной query строки.
        safe_query = urlencode(safe_query_pairs, doseq=True)
        # Сборка полного URL обратно с безопасным query.
        return urlunparse(parsed._replace(query=safe_query))

    def _mask_api_key_in_params(self, query_params: dict[str, Any]) -> dict[str, Any]:
        """Маскирует значение api_key в словаре query-параметров.

        Args:
            query_params: Словарь query-параметров.

        Returns:
            dict[str, Any]: Копия параметров с маскированным api_key.
        """

        # Копирование словаря query-параметров перед модификацией.
        safe_params = dict(query_params)
        if "api_key" in safe_params:
            safe_params["api_key"] = "***"
        return safe_params

