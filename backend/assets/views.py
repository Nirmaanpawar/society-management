from rest_framework import generics

from .models import Asset
from .serializers import AssetSerializer
from accounts.permissions import (
    IsAuthenticatedReadOnly,
    is_platform_admin,
    society_ids_for,
)


class AssetListCreateView(generics.ListCreateAPIView):

    serializer_class = AssetSerializer
    permission_classes = [IsAuthenticatedReadOnly]

    def get_queryset(self):

        queryset = Asset.objects.select_related("building", "building__society", "category", "assigned_to")
        if not is_platform_admin(self.request.user):
            queryset = queryset.filter(
                building__society_id__in=society_ids_for(self.request.user)
            )

        status = self.request.query_params.get("status")
        building = self.request.query_params.get("building")
        assigned_to = self.request.query_params.get("assigned_to")

        if status:
            queryset = queryset.filter(status=status)

        if building:
            queryset = queryset.filter(building_id=building)

        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)

        return queryset


class AssetDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = AssetSerializer
    permission_classes = [IsAuthenticatedReadOnly]

    def get_queryset(self):
        queryset = Asset.objects.select_related("building", "building__society", "category", "assigned_to")
        if not is_platform_admin(self.request.user):
            queryset = queryset.filter(
                building__society_id__in=society_ids_for(self.request.user)
            )
        return queryset
