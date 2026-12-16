from rest_framework import serializers

from accounts.models import User
from accounts.permissions import can_manage_society
from buildings.models import Building
from .models import Asset, AssetCategory


class AssetSerializer(serializers.ModelSerializer):
    building = serializers.PrimaryKeyRelatedField(queryset=Building.objects.all())
    category = serializers.PrimaryKeyRelatedField(queryset=AssetCategory.objects.all())
    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True), required=False, allow_null=True
    )

    class Meta:
        model = Asset
        fields = ["id", "name", "category", "serial_number", "status", "building", "assigned_to"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        building = attrs.get("building", getattr(self.instance, "building", None))
        request = self.context.get("request")
        if building and request and not can_manage_society(request.user, building.society):
            raise serializers.ValidationError({"building": "You cannot manage this society."})
        assigned = attrs.get("assigned_to")
        if assigned and building and request:
            from accounts.permissions import active_society_roles, TECHNICIAN_ROLES
            if not active_society_roles(assigned, TECHNICIAN_ROLES).filter(society=building.society).exists():
                raise serializers.ValidationError({"assigned_to": "The user is not an active technician in this society."})
        status = attrs.get("status")
        if status is not None and not status.strip():
            raise serializers.ValidationError({"status": "This field may not be blank."})
        return attrs
