from rest_framework import serializers
from .models import Maintenance
from assets.models import Asset
from accounts.models import User
from accounts.permissions import (
    active_society_roles, can_manage_society, is_platform_admin,
    has_society_role,
    TECHNICIAN_ROLES,
)


class MaintenanceSerializer(serializers.ModelSerializer):

    asset = serializers.PrimaryKeyRelatedField(
        queryset=Asset.objects.all()
    )

    reported_by = serializers.PrimaryKeyRelatedField(
        read_only=True
    )

    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        required=False,
        allow_null=True
    )


    class Meta:
        model = Maintenance

        fields = [
            "id",
            "asset",
            "reported_by",
            "assigned_to",
            "issue_description",
            "status",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        asset = attrs.get("asset", getattr(self.instance, "asset", None))
        request = self.context.get("request")
        if asset and request:
            society = asset.building.society
            has_access = (
                is_platform_admin(request.user)
                or has_society_role(request.user, society)
            )
            if not has_access:
                raise serializers.ValidationError({"asset": "You do not have an active role in this asset's society."})

            assignee = attrs.get("assigned_to")
            if assignee and not active_society_roles(assignee, TECHNICIAN_ROLES).filter(society=society).exists():
                raise serializers.ValidationError({"assigned_to": "The assignee must be an active technician in this society."})

            if not is_platform_admin(request.user) and not can_manage_society(request.user, society):
                if self.instance is None:
                    # Non-managers cannot assign technicians or override default "OPEN" status on creation
                    attrs.pop("assigned_to", None)
                    attrs.pop("status", None)
                else:
                    if "asset" in attrs and attrs["asset"] != getattr(self.instance, "asset", None):
                        raise serializers.ValidationError({"asset": "Only managers can move a request to another asset."})
                    if "assigned_to" in attrs and attrs["assigned_to"] != getattr(self.instance, "assigned_to", None):
                        raise serializers.ValidationError({"assigned_to": "Only facility managers can assign technicians."})
        return attrs
