from rest_framework import serializers

from accounts.models import User
from accounts.permissions import can_manage_society, is_platform_admin
from societies.models import Society
from .models import UserSocietyRole


OPERATIONAL_ASSIGNABLE_ROLES = {
    UserSocietyRole.RoleChoices.TECHNICIAN,
    UserSocietyRole.RoleChoices.WATCHMAN,
    UserSocietyRole.RoleChoices.MEMBER,
}


class UserSocietyRoleSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(is_active=True))
    username = serializers.CharField(source="user.username", read_only=True)
    society = serializers.PrimaryKeyRelatedField(queryset=Society.objects.all())
    society_name = serializers.CharField(source="society.name", read_only=True)

    class Meta:
        model = UserSocietyRole
        fields = [
            "id",
            "user",
            "username",
            "society",
            "society_name",
            "role",
            "start_date",
            "end_date",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "username", "society_name", "created_at", "updated_at"]

    def validate(self, attrs):
        society = attrs.get("society", getattr(self.instance, "society", None))
        role = attrs.get("role", getattr(self.instance, "role", None))
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({"end_date": "End date cannot be earlier than start date."})

        request = self.context.get("request")
        if request and not is_platform_admin(request.user):
            if not can_manage_society(request.user, society):
                raise serializers.ValidationError({"society": "You cannot manage roles in this society."})
            if role not in OPERATIONAL_ASSIGNABLE_ROLES:
                raise serializers.ValidationError(
                    {"role": "Only platform administrators can assign leadership, financial, or facility manager roles."}
                )

        return attrs
