from rest_framework import serializers
from .models import Maintenance
from assets.models import Asset
from accounts.models import User


class MaintenanceSerializer(serializers.ModelSerializer):

    asset = serializers.PrimaryKeyRelatedField(
        queryset=Asset.objects.all()
    )

    reported_by = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all()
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