from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsAdminOrFacilityManager

from .models import Building
from .serializers import BuildingSerializer


class BuildingListCreateView(generics.ListCreateAPIView):

    queryset = Building.objects.all()

    serializer_class = BuildingSerializer

    permission_classes = [
        IsAuthenticated,
        IsAdminOrFacilityManager
    ]