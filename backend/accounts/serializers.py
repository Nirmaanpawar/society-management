from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from user_society_roles.models import UserSocietyRole
from .models import User
from .permissions import active_society_roles


class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "phone",
            "is_platform_admin",
        ]


class ActiveSocietyRoleSerializer(serializers.ModelSerializer):
    society_name = serializers.CharField(source="society.name", read_only=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = UserSocietyRole
        fields = [
            "id",
            "society",
            "society_name",
            "role",
            "role_display",
            "start_date",
            "end_date",
        ]


class UserMeSerializer(UserSerializer):
    society_roles = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ["society_roles"]

    @extend_schema_field(ActiveSocietyRoleSerializer(many=True))
    def get_society_roles(self, obj):
        roles = active_society_roles(obj).select_related("society").order_by("society__name", "role")
        return ActiveSocietyRoleSerializer(roles, many=True).data