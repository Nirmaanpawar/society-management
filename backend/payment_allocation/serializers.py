from decimal import Decimal
from django.db.models import Sum
from rest_framework import serializers

from accounts.permissions import can_manage_billing
from maintenance_charge.models import MaintenanceCharge
from payments.models import Payment
from .models import PaymentAllocation


class PaymentAllocationSerializer(serializers.ModelSerializer):
    payment = serializers.PrimaryKeyRelatedField(
        queryset=Payment.objects.select_related("unit", "unit__building", "unit__building__society")
    )
    maintenance_charge = serializers.PrimaryKeyRelatedField(
        queryset=MaintenanceCharge.objects.select_related("unit", "unit__building", "unit__building__society")
    )
    unit_id = serializers.IntegerField(source="payment.unit_id", read_only=True)
    unit_number = serializers.CharField(source="payment.unit.unit_number", read_only=True)
    society_id = serializers.IntegerField(source="payment.unit.building.society_id", read_only=True)
    billing_month = serializers.DateField(source="maintenance_charge.billing_month", read_only=True)
    payment_date = serializers.DateField(source="payment.payment_date", read_only=True)

    class Meta:
        model = PaymentAllocation
        fields = [
            "id",
            "payment",
            "maintenance_charge",
            "amount",
            "unit_id",
            "unit_number",
            "society_id",
            "billing_month",
            "payment_date",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "unit_id",
            "unit_number",
            "society_id",
            "billing_month",
            "payment_date",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        payment = attrs.get("payment", getattr(self.instance, "payment", None))
        charge = attrs.get("maintenance_charge", getattr(self.instance, "maintenance_charge", None))
        amount = attrs.get("amount", getattr(self.instance, "amount", None))

        if payment is None:
            raise serializers.ValidationError({"payment": "This field is required."})
        if charge is None:
            raise serializers.ValidationError({"maintenance_charge": "This field is required."})

        request = self.context.get("request")
        society = payment.unit.building.society
        if request and not can_manage_billing(request.user, society):
            raise serializers.ValidationError({"payment": "You cannot manage payment allocations in this society."})

        if payment.unit.building.society_id != charge.unit.building.society_id:
            raise serializers.ValidationError(
                {"maintenance_charge": "Payment and maintenance charge must belong to the same society."}
            )
        if payment.unit_id != charge.unit_id:
            raise serializers.ValidationError(
                {"maintenance_charge": "Payment and maintenance charge must belong to the same unit."}
            )
        if payment.status in (Payment.Status.FAILED, Payment.Status.CANCELLED):
            raise serializers.ValidationError(
                {"payment": "Cannot allocate funds from a failed or cancelled payment."}
            )
        if amount is not None and amount <= Decimal("0.00"):
            raise serializers.ValidationError({"amount": "Allocation amount must be greater than zero."})

        if PaymentAllocation.objects.filter(
            payment=payment, maintenance_charge=charge
        ).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError(
                {"maintenance_charge": "This payment is already allocated to this maintenance charge."}
            )

        if amount is not None:
            existing_payment_total = (
                PaymentAllocation.objects.filter(payment=payment)
                .exclude(pk=getattr(self.instance, "pk", None))
                .aggregate(total=Sum("amount"))["total"]
                or Decimal("0.00")
            )
            if existing_payment_total + amount > payment.amount:
                raise serializers.ValidationError(
                    {"amount": "Total allocations cannot exceed the payment amount."}
                )

            existing_charge_total = (
                PaymentAllocation.objects.filter(maintenance_charge=charge)
                .exclude(pk=getattr(self.instance, "pk", None))
                .aggregate(total=Sum("amount"))["total"]
                or Decimal("0.00")
            )
            if existing_charge_total + amount > charge.amount:
                raise serializers.ValidationError(
                    {"amount": "Total allocations cannot exceed the maintenance charge amount."}
                )

        return attrs
