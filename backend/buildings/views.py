from rest_framework import generics

from accounts.mixins import ProtectedDeleteMixin
from accounts.permissions import (
    IsAuthenticatedReadOnly,
    is_platform_admin,
    society_ids_for,
)
from .models import Building, Unit
from .serializers import BuildingSerializer, UnitSerializer


class BuildingListCreateView(generics.ListCreateAPIView):

    serializer_class = BuildingSerializer

    permission_classes = [
        IsAuthenticatedReadOnly
    ]

    def get_queryset(self):
        if is_platform_admin(self.request.user):
            return Building.objects.all()
        return Building.objects.filter(
            society_id__in=society_ids_for(self.request.user)
        )


class BuildingDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):

    serializer_class = BuildingSerializer
    protected_error_message = "Cannot delete building while units or dependent records exist."

    permission_classes = [
        IsAuthenticatedReadOnly
    ]

    def get_queryset(self):
        if is_platform_admin(self.request.user):
            return Building.objects.all()
        return Building.objects.filter(
            society_id__in=society_ids_for(self.request.user)
        )


class UnitListCreateView(generics.ListCreateAPIView):
    serializer_class = UnitSerializer
    permission_classes = [IsAuthenticatedReadOnly]

    def get_queryset(self):
        queryset = Unit.objects.select_related("building", "building__society").order_by("id")
        if not is_platform_admin(self.request.user):
            queryset = queryset.filter(building__society_id__in=society_ids_for(self.request.user))

        building_id = self.request.query_params.get("building")
        floor = self.request.query_params.get("floor")
        unit_status = self.request.query_params.get("status")
        if building_id:
            queryset = queryset.filter(building_id=building_id)
        if floor:
            queryset = queryset.filter(floor=floor)
        if unit_status:
            queryset = queryset.filter(status=unit_status)
        return queryset


class UnitDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = UnitSerializer
    permission_classes = [IsAuthenticatedReadOnly]
    protected_error_message = "Cannot delete unit while ownerships, charges, or payments exist."

    def get_queryset(self):
        queryset = Unit.objects.select_related("building", "building__society").order_by("id")
        if not is_platform_admin(self.request.user):
            queryset = queryset.filter(building__society_id__in=society_ids_for(self.request.user))
        return queryset
