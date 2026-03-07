"""Core admin customizations."""

# Импорт admin для настройки общей административной панели.
from django.contrib import admin

# Инициализация заголовков админ-панели в проектном стиле.
admin.site.site_header = "OpenDota Manager"
admin.site.site_title = "OpenDota Manager"
admin.site.index_title = "Управление данными OpenDota"

