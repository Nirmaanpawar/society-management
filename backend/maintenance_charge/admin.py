from django.contrib import admin

from .models import MaintenanceCharge


@admin.register(MaintenanceCharge)
class MaintenanceChargeAdmin(admin.ModelAdmin):
    list_display = ("id", "unit", "billing_month", "amount", "due_date")
    list_filter = ("billing_month", "due_date")
    search_fields = ("unit__unit_number", "unit__building__name")
