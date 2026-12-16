from django.db.models import Count
from rest_framework import generics

from accounts.mixins import ProtectedDeleteMixin
from accounts.permissions import (
    IsPlatformAdminOrSocietyReadOnly,
    is_platform_admin,
    society_ids_for,
)
from .models import Society
from .serializers import SocietySerializer


class SocietyListCreateView(generics.ListCreateAPIView):
    serializer_class = SocietySerializer
    permission_classes = [IsPlatformAdminOrSocietyReadOnly]

    def get_queryset(self):
        queryset = Society.objects.annotate(_building_count=Count("buildings")).order_by("id")
        if not is_platform_admin(self.request.user):
            queryset = queryset.filter(id__in=society_ids_for(self.request.user))

        city = self.request.query_params.get("city")
        reg_status = self.request.query_params.get("registration_status")
        if city:
            queryset = queryset.filter(city__iexact=city)
        if reg_status:
            queryset = queryset.filter(registration_status=reg_status)
        return queryset


class SocietyDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SocietySerializer
    permission_classes = [IsPlatformAdminOrSocietyReadOnly]
    protected_error_message = "Cannot delete society while buildings or related records exist."

    def get_queryset(self):
        queryset = Society.objects.annotate(_building_count=Count("buildings")).order_by("id")
        if not is_platform_admin(self.request.user):
            queryset = queryset.filter(id__in=society_ids_for(self.request.user))
        return queryset
