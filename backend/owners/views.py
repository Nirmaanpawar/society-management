from django.db.models import Q
from rest_framework import generics

from accounts.mixins import ProtectedDeleteMixin
from accounts.permissions import (
    FACILITY_MANAGER_ROLES,
    IsOwnerOrSocietyManager,
    is_platform_admin,
    society_ids_for,
)
from .models import Owner
from .serializers import OwnerSerializer


class OwnerListCreateView(generics.ListCreateAPIView):
    serializer_class = OwnerSerializer
    permission_classes = [IsOwnerOrSocietyManager]

    def get_queryset(self):
        user = self.request.user
        queryset = Owner.objects.select_related("user").prefetch_related("units").order_by("id")
        if not is_platform_admin(user):
            manager_societies = society_ids_for(user, FACILITY_MANAGER_ROLES)
            queryset = queryset.filter(
                Q(ownerships__unit__building__society_id__in=manager_societies)
                | Q(user=user)
            ).distinct()

        unit_id = self.request.query_params.get("unit")
        search = self.request.query_params.get("search")
        if unit_id:
            queryset = queryset.filter(ownerships__unit_id=unit_id).distinct()
        if search:
            queryset = queryset.filter(
                Q(full_name__icontains=search) | Q(phone__icontains=search)
            )
        return queryset


class OwnerDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OwnerSerializer
    permission_classes = [IsOwnerOrSocietyManager]
    protected_error_message = "Cannot delete owner while ownership records exist."

    def get_queryset(self):
        user = self.request.user
        queryset = Owner.objects.select_related("user").prefetch_related("units").order_by("id")
        if is_platform_admin(user):
            return queryset
        manager_societies = society_ids_for(user, FACILITY_MANAGER_ROLES)
        return queryset.filter(
            Q(ownerships__unit__building__society_id__in=manager_societies)
            | Q(user=user)
        ).distinct()
