from rest_framework import serializers
from .models import Asset
from buildings.serializers import BuildingSerializer
from accounts.serializers import UserSerializer
from accounts.models import User

class AssetSerializer(serializers.ModelSerializer):

    building = BuildingSerializer(read_only=True)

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