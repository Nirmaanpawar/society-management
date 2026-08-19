from rest_framework import serializers
from .models import Asset
from buildings.models import Building
from accounts.models import User


class AssetSerializer(serializers.ModelSerializer):

    building = serializers.PrimaryKeyRelatedField(
        queryset=Building.objects.all()
    )

    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        required=False,
        allow_null=True
    )


    class Meta:
        model = Asset
        fields = [
            "id",
            "name",
            "category",
            "serial_number",
            "status",
            "building",
            "assigned_to",
        ]