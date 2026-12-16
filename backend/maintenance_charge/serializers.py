from decimal import Decimal
from django.db.models import Sum
from rest_framework import serializers

from accounts.permissions import can_manage_billing
from buildings.models import Unit
from .models import MaintenanceCharge


class MaintenanceChargeSerializer(serializers.ModelSerializer):
    unit = serializers.PrimaryKeyRelatedField(
        queryset=Unit.objects.select_related("building", "building__society")
    )
    unit_number = serializers.CharField(source="unit.unit_number", read_only=True)
    building_name = serializers.CharField(source="unit.building.name", read_only=True)
    society_id = serializers.IntegerField(source="unit.building.society_id", read_only=True)
    allocated_amount = serializers.SerializerMethodField()
    balance_due = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceCharge
        fields = [
            "id",
            "unit",
            "unit_number",
            "building_name",
            "society_id",
            "billing_month",
            "amount",
            "due_date",
            "remarks",
            "allocated_amount",
            "balance_due",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "unit_number",
            "building_name",
            "society_id",
            "allocated_amount",
            "balance_due",
            "created_at",
            "updated_at",
        ]

    def _get_allocated_decimal(self, obj):
        annotated = getattr(obj, "_allocated_amount", None)
        if annotated is not None:
            return annotated
        return obj.payment_allocations.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    def get_allocated_amount(self, obj) -> str:
        return f"{self._get_allocated_decimal(obj):.2f}"

    def get_balance_due(self, obj) -> str:
        balance = obj.amount - self._get_allocated_decimal(obj)
        return f"{balance:.2f}"

    def validate(self, attrs):
        unit = attrs.get("unit", getattr(self.instance, "unit", None))
        billing_month = attrs.get("billing_month", getattr(self.instance, "billing_month", None))
        amount = attrs.get("amount", getattr(self.instance, "amount", None))

        if unit is None:
            raise serializers.ValidationError({"unit": "This field is required."})

        request = self.context.get("request")
        if request and not can_manage_billing(request.user, unit.building.society):
            raise serializers.ValidationError({"unit": "You cannot manage maintenance charges in this society."})

        if billing_month is not None and billing_month.day != 1:
            raise serializers.ValidationError({"billing_month": "Billing month must be the first day of the month."})

        if amount is not None and amount < Decimal("0.00"):
            raise serializers.ValidationError({"amount": "Amount cannot be negative."})

        if billing_month and MaintenanceCharge.objects.filter(
            unit=unit, billing_month=billing_month
        ).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError(
                {"billing_month": "A maintenance charge for this unit and billing month already exists."}
            )

        if self.instance is not None and amount is not None:
            allocated = self._get_allocated_decimal(self.instance)
            if amount < allocated:
                raise serializers.ValidationError(
                    {"amount": "Charge amount cannot be reduced below already allocated payments."}
                )

        return attrs
