from django.contrib import admin

from .models import Meeting


@admin.register(Meeting)
class MeetingAdmin(admin.ModelAdmin):
    list_display = ("id", "society", "meeting_type", "title", "scheduled_at", "status")
    list_filter = ("meeting_type", "status", "society")
    search_fields = ("title", "venue")
