from rest_framework import generics
from django.db.models import Q

from .models import Maintenance
from .serializers import MaintenanceSerializer
from accounts.permissions import (
    IsMaintenanceUser,
    IsMaintenanceEditor, is_platform_admin, society_ids_for,
    MANAGER_ROLES, TECHNICIAN_ROLES,
)


class MaintenanceListCreateView(generics.ListCreateAPIView):

    serializer_class = MaintenanceSerializer
    permission_classes = [IsMaintenanceUser]

    def get_queryset(self):
        user = self.request.user
        queryset = Maintenance.objects.select_related("asset__building__society", "reported_by", "assigned_to")
        if is_platform_admin(user):
            return queryset

        manager_societies = society_ids_for(user, MANAGER_ROLES)
        technician_societies = society_ids_for(user, TECHNICIAN_ROLES)
        all_user_societies = society_ids_for(user)

        queryset = queryset.filter(
            Q(asset__building__society_id__in=manager_societies)
            | Q(asset__building__society_id__in=technician_societies, assigned_to=user)
            | Q(asset__building__society_id__in=all_user_societies, reported_by=user)
        ).distinct()

        status = self.request.query_params.get("status")
        assigned_to = self.request.query_params.get("assigned_to")

        if status:
            queryset = queryset.filter(status=status)

        if assigned_to:
            queryset = queryset.filter(
                assigned_to_id=assigned_to
            )

        return queryset

    def perform_create(self, serializer):

        serializer.save(
            reported_by=self.request.user
        )


class MaintenanceDetailView(
    generics.RetrieveUpdateDestroyAPIView
):

    serializer_class = MaintenanceSerializer
    permission_classes = [IsMaintenanceEditor]

    def get_queryset(self):
        user = self.request.user
        queryset = Maintenance.objects.select_related("asset__building__society", "reported_by", "assigned_to")
        if is_platform_admin(user):
            return queryset
        manager_societies = society_ids_for(user, MANAGER_ROLES)
        technician_societies = society_ids_for(user, TECHNICIAN_ROLES)
        all_user_societies = society_ids_for(user)
        return queryset.filter(
            Q(asset__building__society_id__in=manager_societies)
            | Q(asset__building__society_id__in=technician_societies, assigned_to=user)
            | Q(asset__building__society_id__in=all_user_societies, reported_by=user)
        ).distinct()
