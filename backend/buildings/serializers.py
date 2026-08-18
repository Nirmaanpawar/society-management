from rest_framework import serializers
from .models import Building


class BuildingSerializer(serializers.ModelSerializer):

    class Meta:
        model = Building
        fields = "__all__"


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