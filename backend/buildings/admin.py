from django.contrib import admin
from .models import Building, Unit


@admin.register(Building)
class BuildingAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "city",
        "manager",
        "created_at",
    )


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):

    list_display = (
        "unit_number",
        "building",
        "floor",
        "configuration",
        "status",
        "area_sqft",
    )
    list_filter = ("status", "building")
    search_fields = ("unit_number", "building__name")