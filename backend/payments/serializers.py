from decimal import Decimal
from django.db.models import Sum
from rest_framework import serializers

from accounts.permissions import can_manage_billing
from buildings.models import Unit
from owners.models import Owner
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    unit = serializers.PrimaryKeyRelatedField(
        queryset=Unit.objects.select_related("building", "building__society")
    )
    unit_number = serializers.CharField(source="unit.unit_number", read_only=True)
    building_name = serializers.CharField(source="unit.building.name", read_only=True)
    society_id = serializers.IntegerField(source="unit.building.society_id", read_only=True)
    paid_by_owner = serializers.PrimaryKeyRelatedField(
        queryset=Owner.objects.all(),
        required=False,
        allow_null=True,
    )
    paid_by_owner_name = serializers.SerializerMethodField()
    allocated_amount = serializers.SerializerMethodField()
    unallocated_amount = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id",
            "unit",
            "unit_number",
            "building_name",
            "society_id",
            "amount",
            "payment_date",
            "method",
            "status",
            "transaction_reference",
            "paid_by_owner",
            "paid_by_owner_name",
            "remarks",
            "allocated_amount",
            "unallocated_amount",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "unit_number",
            "building_name",
            "society_id",
            "paid_by_owner_name",
            "allocated_amount",
            "unallocated_amount",
            "created_at",
            "updated_at",
        ]

    def get_paid_by_owner_name(self, obj) -> str | None:
        return obj.paid_by_owner.full_name if obj.paid_by_owner_id else None

    def _get_allocated_decimal(self, obj):
        annotated = getattr(obj, "_allocated_amount", None)
        if annotated is not None:
            return annotated
        return obj.allocations.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    def get_allocated_amount(self, obj) -> str:
        return f"{self._get_allocated_decimal(obj):.2f}"

    def get_unallocated_amount(self, obj) -> str:
        remaining = obj.amount - self._get_allocated_decimal(obj)
        return f"{remaining:.2f}"

    def validate(self, attrs):
        unit = attrs.get("unit", getattr(self.instance, "unit", None))
        amount = attrs.get("amount", getattr(self.instance, "amount", None))
        new_status = attrs.get("status", getattr(self.instance, "status", Payment.Status.COMPLETED))
        ref = attrs.get("transaction_reference", getattr(self.instance, "transaction_reference", None))

        if unit is None:
            raise serializers.ValidationError({"unit": "This field is required."})

        request = self.context.get("request")
        if request and not can_manage_billing(request.user, unit.building.society):
            raise serializers.ValidationError({"unit": "You cannot manage payments in this society."})

        if amount is not None and amount <= Decimal("0.00"):
            raise serializers.ValidationError({"amount": "Payment amount must be greater than zero."})

        if ref is not None:
            cleaned_ref = ref.strip()
            if "transaction_reference" in attrs:
                attrs["transaction_reference"] = cleaned_ref or None
            if cleaned_ref and Payment.objects.filter(transaction_reference=cleaned_ref).exclude(
                pk=getattr(self.instance, "pk", None)
            ).exists():
                raise serializers.ValidationError(
                    {"transaction_reference": "A payment with this transaction reference already exists."}
                )

        if self.instance is not None:
            allocated = self._get_allocated_decimal(self.instance)
            if amount is not None and amount < allocated:
                raise serializers.ValidationError(
                    {"amount": "Payment amount cannot be reduced below already allocated amounts."}
                )
            if allocated > Decimal("0.00") and new_status in (Payment.Status.FAILED, Payment.Status.CANCELLED):
                raise serializers.ValidationError(
                    {"status": "Cannot mark payment as failed or cancelled while allocations exist."}
                )

        return attrs
