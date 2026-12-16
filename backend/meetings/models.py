from django.db import models

from societies.models import Society


class Meeting(models.Model):

    class MeetingType(models.TextChoices):
        AGM = "AGM", "Annual General Meeting"
        EGM = "EGM", "Extraordinary General Meeting"
        COMMITTEE = "COMMITTEE", "Managing Committee Meeting"
        SPECIAL = "SPECIAL", "Special General Meeting"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.AutoField(primary_key=True)

    society = models.ForeignKey(
        Society,
        on_delete=models.PROTECT,
        related_name="meetings",
    )

    meeting_type = models.CharField(
        max_length=50,
        choices=MeetingType.choices,
    )

    title = models.CharField(
        max_length=200
    )

    scheduled_at = models.DateTimeField()

    venue = models.CharField(
        max_length=200,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )

    notice_date = models.DateField(
        null=True,
        blank=True,
    )

    agenda = models.TextField(
        blank=True,
    )

    quorum_required = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    minutes = models.TextField(
        blank=True,
    )

    minutes_file_path = models.CharField(
        max_length=500,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title