from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from .models import Asset
from .serializers import AssetSerializer
from accounts.permissions import IsAdminOrFacilityManager

class AssetListCreateView(generics.ListCreateAPIView):

    queryset = Asset.objects.all()

    serializer_class = AssetSerializer

    permission_classes = [
        IsAuthenticated,
        IsAdminOrFacilityManager
    ]