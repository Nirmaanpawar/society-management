from django.contrib import admin

from .models import Ownership


@admin.register(Ownership)
class OwnershipAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "unit",
        "owner",
        "is_primary",
        "ownership_percentage",
        "acquisition_type",
        "start_date",
        "end_date",
    )
    list_filter = ("is_primary", "acquisition_type")
    search_fields = ("owner__full_name", "unit__unit_number", "reference_no")
