from rest_framework import serializers

from accounts.models import User
from accounts.permissions import can_manage_society
from societies.models import Society
from .models import Building, Unit


class BuildingSerializer(serializers.ModelSerializer):
    society = serializers.PrimaryKeyRelatedField(queryset=Society.objects.all())
    manager = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True), required=False, allow_null=True
    )

    class Meta:
        model = Building
        fields = [
            "id", "name", "address", "city", "pincode", "society",
            "manager", "floor_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        society = attrs.get("society", getattr(self.instance, "society", None))
        if society is None:
            raise serializers.ValidationError({"society": "This field is required."})
        request = self.context.get("request")
        if request and not can_manage_society(request.user, society):
            raise serializers.ValidationError({"society": "You cannot manage this society."})

        manager = attrs.get("manager", getattr(self.instance, "manager", None))
        if manager and not can_manage_society(manager, society):
            raise serializers.ValidationError({"manager": "The manager must have an active manager role in this society."})

        name = attrs.get("name", getattr(self.instance, "name", None))
        if name and Building.objects.filter(society=society, name=name).exclude(
            pk=getattr(self.instance, "pk", None)
        ).exists():
            raise serializers.ValidationError({"name": "A building with this name already exists in this society."})
        return attrs


class UnitSerializer(serializers.ModelSerializer):
    building = serializers.PrimaryKeyRelatedField(queryset=Building.objects.select_related("society"))
    building_name = serializers.CharField(source="building.name", read_only=True)
    society_id = serializers.IntegerField(source="building.society_id", read_only=True)

    class Meta:
        model = Unit
        fields = [
            "id",
            "building",
            "building_name",
            "society_id",
            "floor",
            "unit_number",
            "configuration",
            "status",
            "area_sqft",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "building_name", "society_id", "created_at", "updated_at"]

    def validate(self, attrs):
        building = attrs.get("building", getattr(self.instance, "building", None))
        if building is None:
            raise serializers.ValidationError({"building": "This field is required."})

        request = self.context.get("request")
        if request and not can_manage_society(request.user, building.society):
            raise serializers.ValidationError({"building": "You cannot manage units in this society."})

        floor = attrs.get("floor", getattr(self.instance, "floor", None))
        if floor is not None and floor <= 0:
            raise serializers.ValidationError({"floor": "Floor must be a positive integer."})

        area_sqft = attrs.get("area_sqft", getattr(self.instance, "area_sqft", None))
        if area_sqft is not None and area_sqft <= 0:
            raise serializers.ValidationError({"area_sqft": "Area must be greater than zero."})

        unit_number = attrs.get("unit_number", getattr(self.instance, "unit_number", None))
        if unit_number and Unit.objects.filter(building=building, unit_number=unit_number).exclude(
            pk=getattr(self.instance, "pk", None)
        ).exists():
            raise serializers.ValidationError(
                {"unit_number": "A unit with this number already exists in this building."}
            )
        return attrs
