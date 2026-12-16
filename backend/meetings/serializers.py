from rest_framework import serializers

from accounts.permissions import can_manage_governance
from societies.models import Society
from .models import Meeting


class MeetingSerializer(serializers.ModelSerializer):
    society = serializers.PrimaryKeyRelatedField(queryset=Society.objects.all())
    society_name = serializers.CharField(source="society.name", read_only=True)
    resolution_count = serializers.SerializerMethodField()

    class Meta:
        model = Meeting
        fields = [
            "id",
            "society",
            "society_name",
            "meeting_type",
            "title",
            "scheduled_at",
            "venue",
            "status",
            "notice_date",
            "agenda",
            "quorum_required",
            "minutes",
            "minutes_file_path",
            "resolution_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "society_name", "resolution_count", "created_at", "updated_at"]

    def get_resolution_count(self, obj) -> int:
        annotated = getattr(obj, "_resolution_count", None)
        if annotated is not None:
            return annotated
        return obj.resolutions.count()

    def validate(self, attrs):
        society = attrs.get("society", getattr(self.instance, "society", None))
        scheduled_at = attrs.get("scheduled_at", getattr(self.instance, "scheduled_at", None))
        notice_date = attrs.get("notice_date", getattr(self.instance, "notice_date", None))

        if society is None:
            raise serializers.ValidationError({"society": "This field is required."})

        request = self.context.get("request")
        if request and not can_manage_governance(request.user, society):
            raise serializers.ValidationError({"society": "You cannot manage meetings in this society."})

        if notice_date and scheduled_at and notice_date > scheduled_at.date():
            raise serializers.ValidationError(
                {"notice_date": "Notice date cannot be after the scheduled meeting date."}
            )

        return attrs
