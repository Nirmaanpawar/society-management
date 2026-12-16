from django.contrib import admin

from .models import Society


@admin.register(Society)
class SocietyAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "registration_status",
        "city",
        "state",
        "contact_phone",
    )
    list_filter = ("registration_status", "city", "state")
    search_fields = ("name", "registration_number", "city")
