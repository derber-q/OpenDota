#!/bin/sh
# Инициализация fail-fast режима для остановки при первой ошибке.
set -e

# Применяем миграции БД перед запуском веб-приложения и воркеров.
python manage.py migrate

# Собираем static assets в STATIC_ROOT для единообразной среды контейнеров.
python manage.py collectstatic --noinput

# Опционально синхронизируем metadata OpenDota при старте стека.
if [ "${SYNC_METADATA_ON_STARTUP:-1}" = "1" ]; then
  python manage.py sync_opendota_metadata
else
  echo "SYNC_METADATA_ON_STARTUP=0: синхронизация metadata пропущена."
fi
