from django.contrib import admin

from .models import Resolution


@admin.register(Resolution)
class ResolutionAdmin(admin.ModelAdmin):
    list_display = ("id", "meeting", "resolution_number", "title", "status")
    list_filter = ("status", "meeting__society")
    search_fields = ("resolution_number", "title")
