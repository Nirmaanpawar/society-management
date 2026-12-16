from rest_framework import generics

from accounts.permissions import (
    IsGovernanceManagerOrSocietyReadOnly,
    is_platform_admin,
    society_ids_for,
)
from .models import Resolution
from .serializers import ResolutionSerializer


def _resolution_base_queryset():
    return Resolution.objects.select_related("meeting", "meeting__society").order_by("id")


class ResolutionListCreateView(generics.ListCreateAPIView):
    serializer_class = ResolutionSerializer
    permission_classes = [IsGovernanceManagerOrSocietyReadOnly]

    def get_queryset(self):
        user = self.request.user
        queryset = _resolution_base_queryset()
        if not is_platform_admin(user):
            queryset = queryset.filter(meeting__society_id__in=society_ids_for(user))

        meeting_id = self.request.query_params.get("meeting")
        society_id = self.request.query_params.get("society")
        res_status = self.request.query_params.get("status")
        if meeting_id:
            queryset = queryset.filter(meeting_id=meeting_id)
        if society_id:
            queryset = queryset.filter(meeting__society_id=society_id)
        if res_status:
            queryset = queryset.filter(status=res_status)
        return queryset


class ResolutionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ResolutionSerializer
    permission_classes = [IsGovernanceManagerOrSocietyReadOnly]

    def get_queryset(self):
        user = self.request.user
        queryset = _resolution_base_queryset()
        if is_platform_admin(user):
            return queryset
        return queryset.filter(meeting__society_id__in=society_ids_for(user))
