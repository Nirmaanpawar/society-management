from rest_framework import generics
from .models import Building
from .serializers import BuildingSerializer


class BuildingListCreateView(generics.ListCreateAPIView):

    queryset = Building.objects.all()

    serializer_class = BuildingSerializer