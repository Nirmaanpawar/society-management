from rest_framework import serializers

from .models import Society


class SocietySerializer(serializers.ModelSerializer):
    building_count = serializers.SerializerMethodField()

    class Meta:
        model = Society
        fields = [
            "id",
            "name",
            "registration_status",
            "registration_number",
            "registration_date",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "postal_code",
            "contact_phone",
            "contact_email",
            "building_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "building_count", "created_at", "updated_at"]

    def get_building_count(self, obj) -> int:
        annotated = getattr(obj, "_building_count", None)
        if annotated is not None:
            return annotated
        return obj.buildings.count()

    def validate(self, attrs):
        reg_status = attrs.get(
            "registration_status",
            getattr(self.instance, "registration_status", None),
        )
        reg_number = attrs.get(
            "registration_number",
            getattr(self.instance, "registration_number", None),
        )
        reg_date = attrs.get(
            "registration_date",
            getattr(self.instance, "registration_date", None),
        )

        if reg_number == "":
            reg_number = None
            if "registration_number" in attrs:
                attrs["registration_number"] = None

        if reg_status == Society.RegistrationStatus.REGISTERED:
            if not reg_number:
                raise serializers.ValidationError(
                    {"registration_number": "Registration number is required when society is registered."}
                )
            if not reg_date:
                raise serializers.ValidationError(
                    {"registration_date": "Registration date is required when society is registered."}
                )
        elif reg_status == Society.RegistrationStatus.NOT_FORMED:
            if reg_number is not None:
                raise serializers.ValidationError(
                    {"registration_number": "Registration number must be empty when society is not formed."}
                )
            if reg_date is not None:
                raise serializers.ValidationError(
                    {"registration_date": "Registration date must be empty when society is not formed."}
                )
        return attrs
