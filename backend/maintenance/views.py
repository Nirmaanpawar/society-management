from rest_framework import generics

from .models import Maintenance
from .serializers import MaintenanceSerializer
from accounts.permissions import IsAdminOrManager


class MaintenanceListCreateView(generics.ListCreateAPIView):

    queryset = Maintenance.objects.all()
    serializer_class = MaintenanceSerializer
    permission_classes = [IsAdminOrManager]


class MaintenanceDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = Maintenance.objects.all()
    serializer_class = MaintenanceSerializer
    permission_classes = [IsAdminOrManager]