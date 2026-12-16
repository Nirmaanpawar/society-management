from rest_framework import serializers

from accounts.permissions import can_manage_governance
from meetings.models import Meeting
from .models import Resolution


class ResolutionSerializer(serializers.ModelSerializer):
    meeting = serializers.PrimaryKeyRelatedField(queryset=Meeting.objects.select_related("society"))
    meeting_title = serializers.CharField(source="meeting.title", read_only=True)
    society_id = serializers.IntegerField(source="meeting.society_id", read_only=True)

    class Meta:
        model = Resolution
        fields = [
            "id",
            "meeting",
            "meeting_title",
            "society_id",
            "resolution_number",
            "title",
            "description",
            "proposed_action",
            "votes_for",
            "votes_against",
            "votes_abstain",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "meeting_title", "society_id", "created_at", "updated_at"]

    def validate(self, attrs):
        meeting = attrs.get("meeting", getattr(self.instance, "meeting", None))
        resolution_number = attrs.get("resolution_number", getattr(self.instance, "resolution_number", None))

        if meeting is None:
            raise serializers.ValidationError({"meeting": "This field is required."})

        request = self.context.get("request")
        if request and not can_manage_governance(request.user, meeting.society):
            raise serializers.ValidationError({"meeting": "You cannot manage resolutions in this society."})

        if meeting.status == Meeting.Status.CANCELLED:
            raise serializers.ValidationError(
                {"meeting": "Cannot add or modify resolutions for a cancelled meeting."}
            )

        if resolution_number and Resolution.objects.filter(
            meeting=meeting, resolution_number=resolution_number
        ).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError(
                {"resolution_number": "A resolution with this number already exists in this meeting."}
            )

        return attrs
