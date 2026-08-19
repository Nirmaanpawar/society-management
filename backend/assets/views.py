from rest_framework import generics

from .models import Asset
from .serializers import AssetSerializer
from accounts.permissions import IsAdminOrManager


class AssetListCreateView(generics.ListCreateAPIView):

    queryset = Asset.objects.all()
    serializer_class = AssetSerializer
    permission_classes = [IsAdminOrManager]


class AssetDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = Asset.objects.all()
    serializer_class = AssetSerializer
    permission_classes = [IsAdminOrManager]