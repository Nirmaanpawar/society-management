from rest_framework import serializers
from .models import Building
from accounts.serializers import UserSerializer


class BuildingSerializer(serializers.ModelSerializer):

    manager = UserSerializer(read_only=True)

    class Meta:
        model = Building
        fields = [
            "id",
            "name",
            "address",
            "city",
            "pincode",
            "manager",
            "created_at",
            "updated_at",
        ]


    def validate(self, data):
        name = data.get("name")
        city = data.get("city")

        if Building.objects.filter(
            name=name,
            city=city
        ).exists():
            raise serializers.ValidationError(
                "A building with this name already exists in this city."
            )

        return data