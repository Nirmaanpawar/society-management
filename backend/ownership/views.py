from django.db.models import Q
from rest_framework import generics

from accounts.mixins import ProtectedDeleteMixin
from accounts.permissions import (
    FACILITY_MANAGER_ROLES,
    IsOwnershipManagerOrOwnerReadOnly,
    is_platform_admin,
    society_ids_for,
)
from .models import Ownership
from .serializers import OwnershipSerializer


class OwnershipListCreateView(generics.ListCreateAPIView):
    serializer_class = OwnershipSerializer
    permission_classes = [IsOwnershipManagerOrOwnerReadOnly]

    def get_queryset(self):
        user = self.request.user
        queryset = Ownership.objects.select_related(
            "unit", "unit__building", "unit__building__society", "owner", "owner__user"
        ).order_by("id")
        if not is_platform_admin(user):
            manager_societies = society_ids_for(user, FACILITY_MANAGER_ROLES)
            user_societies = society_ids_for(user)
            queryset = queryset.filter(
                Q(unit__building__society_id__in=manager_societies)
                | Q(unit__building__society_id__in=user_societies, owner__user=user)
            ).distinct()

        unit_id = self.request.query_params.get("unit")
        owner_id = self.request.query_params.get("owner")
        building_id = self.request.query_params.get("building")
        is_primary = self.request.query_params.get("is_primary")
        active = self.request.query_params.get("active")

        if unit_id:
            queryset = queryset.filter(unit_id=unit_id)
        if owner_id:
            queryset = queryset.filter(owner_id=owner_id)
        if building_id:
            queryset = queryset.filter(unit__building_id=building_id)
        if is_primary in ("true", "false"):
            queryset = queryset.filter(is_primary=(is_primary == "true"))
        if active in ("true", "false"):
            queryset = queryset.filter(end_date__isnull=(active == "true"))
        return queryset


class OwnershipDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OwnershipSerializer
    permission_classes = [IsOwnershipManagerOrOwnerReadOnly]
    protected_error_message = "Cannot delete ownership while share certificates exist."

    def get_queryset(self):
        user = self.request.user
        queryset = Ownership.objects.select_related(
            "unit", "unit__building", "unit__building__society", "owner", "owner__user"
        ).order_by("id")
        if is_platform_admin(user):
            return queryset
        manager_societies = society_ids_for(user, FACILITY_MANAGER_ROLES)
        user_societies = society_ids_for(user)
        return queryset.filter(
            Q(unit__building__society_id__in=manager_societies)
            | Q(unit__building__society_id__in=user_societies, owner__user=user)
        ).distinct()
