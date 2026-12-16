from rest_framework import serializers

from accounts.models import User
from accounts.permissions import active_society_roles, FACILITY_MANAGER_ROLES, is_platform_admin, society_ids_for
from .models import Owner


class OwnerSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    username = serializers.SerializerMethodField()
    unit_ids = serializers.PrimaryKeyRelatedField(source="units", many=True, read_only=True)

    class Meta:
        model = Owner
        fields = [
            "id",
            "full_name",
            "phone",
            "email",
            "correspondence_address",
            "user",
            "username",
            "unit_ids",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "username", "unit_ids", "created_at", "updated_at"]

    def get_username(self, obj) -> str | None:
        return obj.user.username if obj.user_id else None

    def validate(self, attrs):
        user = attrs.get("user", getattr(self.instance, "user", None))
        if user is not None:
            if Owner.objects.filter(user=user).exclude(pk=getattr(self.instance, "pk", None)).exists():
                raise serializers.ValidationError({"user": "This user is already linked to another owner profile."})

            request = self.context.get("request")
            if request and not is_platform_admin(request.user):
                managed_societies = society_ids_for(request.user, FACILITY_MANAGER_ROLES)
                if not active_society_roles(user).filter(society_id__in=managed_societies).exists():
                    raise serializers.ValidationError(
                        {"user": "Linked user must have an active role in a society you manage."}
                    )
        return attrs
