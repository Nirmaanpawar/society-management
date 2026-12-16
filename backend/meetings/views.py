from django.db.models import Count
from rest_framework import generics

from accounts.mixins import ProtectedDeleteMixin
from accounts.permissions import (
    IsGovernanceManagerOrSocietyReadOnly,
    is_platform_admin,
    society_ids_for,
)
from .models import Meeting
from .serializers import MeetingSerializer


def _meeting_base_queryset():
    return Meeting.objects.select_related("society").annotate(
        _resolution_count=Count("resolutions")
    ).order_by("id")


class MeetingListCreateView(generics.ListCreateAPIView):
    serializer_class = MeetingSerializer
    permission_classes = [IsGovernanceManagerOrSocietyReadOnly]

    def get_queryset(self):
        user = self.request.user
        queryset = _meeting_base_queryset()
        if not is_platform_admin(user):
            queryset = queryset.filter(society_id__in=society_ids_for(user))

        society_id = self.request.query_params.get("society")
        meeting_type = self.request.query_params.get("meeting_type")
        meeting_status = self.request.query_params.get("status")
        if society_id:
            queryset = queryset.filter(society_id=society_id)
        if meeting_type:
            queryset = queryset.filter(meeting_type=meeting_type)
        if meeting_status:
            queryset = queryset.filter(status=meeting_status)
        return queryset


class MeetingDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = MeetingSerializer
    permission_classes = [IsGovernanceManagerOrSocietyReadOnly]
    protected_error_message = "Cannot delete meeting while resolutions exist."

    def get_queryset(self):
        user = self.request.user
        queryset = _meeting_base_queryset()
        if is_platform_admin(user):
            return queryset
        return queryset.filter(society_id__in=society_ids_for(user))
