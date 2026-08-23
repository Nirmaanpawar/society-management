from rest_framework import generics

from .models import Maintenance
from .serializers import MaintenanceSerializer
from accounts.permissions import (
    IsMaintenanceUser,
    IsMaintenanceEditor
)


class MaintenanceListCreateView(generics.ListCreateAPIView):

    serializer_class = MaintenanceSerializer
    permission_classes = [IsMaintenanceUser]

    def get_queryset(self):

        user = self.request.user

        if user.role in ["ADMIN", "FACILITY_MANAGER"]:
            queryset = Maintenance.objects.all()
        else:
            queryset = Maintenance.objects.filter(
                assigned_to=user
            )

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

    queryset = Maintenance.objects.all()
    serializer_class = MaintenanceSerializer
    permission_classes = [IsMaintenanceEditor]