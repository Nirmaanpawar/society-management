from rest_framework import generics

from .models import Asset
from .serializers import AssetSerializer
from accounts.permissions import IsAdminOrManager


class AssetListCreateView(generics.ListCreateAPIView):

    serializer_class = AssetSerializer
    permission_classes = [IsAdminOrManager]

    def get_queryset(self):

        queryset = Asset.objects.all()

        status = self.request.query_params.get("status")
        building = self.request.query_params.get("building")

        if status:
            queryset = queryset.filter(status=status)

        if building:
            queryset = queryset.filter(building_id=building)

        return queryset

class AssetDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = Asset.objects.all()
    serializer_class = AssetSerializer
    permission_classes = [IsAdminOrManager]