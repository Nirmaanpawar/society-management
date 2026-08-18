from rest_framework import serializers
from .models import Asset
from buildings.serializers import BuildingSerializer


class AssetSerializer(serializers.ModelSerializer):

    building = BuildingSerializer(read_only=True)

    class Meta:
        model = Asset
        fields = [
            "id",
            "name",
            "category",
            "serial_number",
            "purchase_date",
            "status",
            "building",
            "created_at",
            "updated_at",
        ]