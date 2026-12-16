from rest_framework import serializers
from .models import ShareCertificate


class ShareCertificateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShareCertificate
        fields = [
            "id",
            "ownership",
            "society",
            "certificate_number",
            "issue_date",
            "status",
            "certificate_file",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        ownership = attrs.get("ownership", getattr(self.instance, "ownership", None))
        society = attrs.get("society", getattr(self.instance, "society", None))

        if ownership and society and ownership.unit.building.society_id != society.id:
            raise serializers.ValidationError({"ownership": "Ownership does not belong to this society."})

        request = self.context.get("request")
        if society and request:
            from accounts.permissions import can_manage_society
            if not can_manage_society(request.user, society):
                raise serializers.ValidationError({"society": "You cannot manage this society."})

        return attrs


class ShareCertificateCancelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShareCertificate
        fields = ["status"]
        read_only_fields = ["status"]
