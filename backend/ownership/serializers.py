from decimal import Decimal
from django.db.models import Sum
from rest_framework import serializers

from accounts.permissions import can_manage_society
from buildings.models import Unit
from owners.models import Owner
from .models import Ownership


class OwnershipSerializer(serializers.ModelSerializer):
    unit = serializers.PrimaryKeyRelatedField(
        queryset=Unit.objects.select_related("building", "building__society")
    )
    unit_number = serializers.CharField(source="unit.unit_number", read_only=True)
    building_id = serializers.IntegerField(source="unit.building_id", read_only=True)
    building_name = serializers.CharField(source="unit.building.name", read_only=True)
    society_id = serializers.IntegerField(source="unit.building.society_id", read_only=True)
    owner = serializers.PrimaryKeyRelatedField(queryset=Owner.objects.all())
    owner_name = serializers.CharField(source="owner.full_name", read_only=True)

    class Meta:
        model = Ownership
        fields = [
            "id",
            "unit",
            "unit_number",
            "building_id",
            "building_name",
            "society_id",
            "owner",
            "owner_name",
            "is_primary",
            "ownership_percentage",
            "start_date",
            "start_date_precision",
            "end_date",
            "end_date_precision",
            "acquisition_type",
            "reference_no",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "unit_number",
            "building_id",
            "building_name",
            "society_id",
            "owner_name",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        unit = attrs.get("unit", getattr(self.instance, "unit", None))
        is_primary = attrs.get("is_primary", getattr(self.instance, "is_primary", None))
        ownership_percentage = attrs.get(
            "ownership_percentage",
            getattr(self.instance, "ownership_percentage", None),
        )
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        start_date_precision = attrs.get(
            "start_date_precision",
            getattr(self.instance, "start_date_precision", None),
        )
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))
        end_date_precision = attrs.get(
            "end_date_precision",
            getattr(self.instance, "end_date_precision", None),
        )

        if unit is None:
            raise serializers.ValidationError({"unit": "This field is required."})

        request = self.context.get("request")
        if request and not can_manage_society(request.user, unit.building.society):
            raise serializers.ValidationError({"unit": "You cannot manage ownerships in this society."})

        if (
            self.instance is not None
            and "unit" in attrs
            and attrs["unit"].building.society_id != self.instance.unit.building.society_id
            and self.instance.share_certificates.exists()
        ):
            raise serializers.ValidationError(
                {"unit": "Cannot move an ownership with share certificates to another society."}
            )

        if (start_date is None) != (start_date_precision is None):
            raise serializers.ValidationError(
                {"start_date_precision": "start_date and start_date_precision must either both be set or both be null."}
            )
        if (end_date is None) != (end_date_precision is None):
            raise serializers.ValidationError(
                {"end_date_precision": "end_date and end_date_precision must either both be set or both be null."}
            )
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({"end_date": "End date cannot be earlier than start date."})

        if is_primary and end_date is None:
            conflict = (
                Ownership.objects.filter(unit=unit, is_primary=True, end_date__isnull=True)
                .exclude(pk=getattr(self.instance, "pk", None))
                .exists()
            )
            if conflict:
                raise serializers.ValidationError(
                    {"is_primary": "This unit already has an active primary owner."}
                )

        if ownership_percentage is not None:
            if ownership_percentage <= 0 or ownership_percentage > Decimal("100.00"):
                raise serializers.ValidationError(
                    {"ownership_percentage": "Ownership percentage must be between 0.01 and 100.00."}
                )
            if end_date is None:
                existing_total = (
                    Ownership.objects.filter(
                        unit=unit,
                        end_date__isnull=True,
                        ownership_percentage__isnull=False,
                    )
                    .exclude(pk=getattr(self.instance, "pk", None))
                    .aggregate(total=Sum("ownership_percentage"))["total"]
                    or Decimal("0.00")
                )
                if existing_total + ownership_percentage > Decimal("100.00"):
                    raise serializers.ValidationError(
                        {"ownership_percentage": "Total active ownership percentage for a unit cannot exceed 100%."}
                    )

        return attrs
