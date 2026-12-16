from rest_framework import generics

from accounts.mixins import ProtectedDeleteMixin
from accounts.permissions import (
    FACILITY_MANAGER_ROLES,
    IsAdminOrManager,
    is_platform_admin,
    society_ids_for,
)
from .models import UserSocietyRole
from .serializers import UserSocietyRoleSerializer


class UserSocietyRoleListCreateView(generics.ListCreateAPIView):
    serializer_class = UserSocietyRoleSerializer
    permission_classes = [IsAdminOrManager]

    def get_queryset(self):
        queryset = UserSocietyRole.objects.select_related("user", "society").order_by("id")
        if not is_platform_admin(self.request.user):
            queryset = queryset.filter(
                society_id__in=society_ids_for(self.request.user, FACILITY_MANAGER_ROLES)
            )

        society = self.request.query_params.get("society")
        user_id = self.request.query_params.get("user")
        role = self.request.query_params.get("role")
        if society:
            queryset = queryset.filter(society_id=society)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if role:
            queryset = queryset.filter(role=role)
        return queryset


class UserSocietyRoleDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = UserSocietyRoleSerializer
    permission_classes = [IsAdminOrManager]

    def get_queryset(self):
        queryset = UserSocietyRole.objects.select_related("user", "society").order_by("id")
        if not is_platform_admin(self.request.user):
            queryset = queryset.filter(
                society_id__in=society_ids_for(self.request.user, FACILITY_MANAGER_ROLES)
            )
        return queryset
