from django.contrib import admin

from .models import PaymentAllocation


@admin.register(PaymentAllocation)
class PaymentAllocationAdmin(admin.ModelAdmin):
    list_display = ("id", "payment", "maintenance_charge", "amount", "created_at")
    search_fields = ("payment__transaction_reference",)
