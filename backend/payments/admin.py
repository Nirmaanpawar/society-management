from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "unit",
        "amount",
        "payment_date",
        "method",
        "status",
        "transaction_reference",
    )
    list_filter = ("method", "status", "payment_date")
    search_fields = ("transaction_reference", "unit__unit_number")
