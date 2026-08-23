from rest_framework import generics

from .models import Maintenance
from .serializers import MaintenanceSerializer
from accounts.permissions import IsAdminOrManager
from accounts.permissions import IsMaintenanceUser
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
            return Maintenance.objects.all()

        return Maintenance.objects.filter(
            assigned_to=user
        )

    def perform_create(self, serializer):

        serializer.save(
            reported_by=self.request.user
        )

class MaintenanceDetailView(
    generics.RetrieveUpdateDestroyAPIView
):

    queryset = Maintenance.objects.all()
    serializer_class = MaintenanceSerializer
    permission_classes = [IsMaintenanceUser]