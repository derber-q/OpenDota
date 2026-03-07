# Используем официальный Python образ для запуска Django приложения.
FROM python:3.12-slim

# Отключаем .pyc и буферизацию stdout для удобства логирования в контейнере.
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Устанавливаем рабочую директорию контейнера.
WORKDIR /app

# Копируем список зависимостей и устанавливаем их заранее для layer cache.
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r /app/requirements.txt

# Копируем исходный код проекта в контейнер.
COPY . /app

# Открываем порт Django runserver.
EXPOSE 8000
