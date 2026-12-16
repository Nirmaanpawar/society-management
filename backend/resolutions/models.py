from django.db import models

from meetings.models import Meeting


class Resolution(models.Model):

    class Status(models.TextChoices):
        PROPOSED = "PROPOSED", "Proposed"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.AutoField(primary_key=True)

    meeting = models.ForeignKey(
        Meeting,
        on_delete=models.PROTECT,
        related_name="resolutions",
    )

    resolution_number = models.CharField(
        max_length=50
    )

    title = models.CharField(
        max_length=200
    )

    description = models.TextField(
        blank=True
    )

    proposed_action = models.TextField(
        blank=True
    )

    votes_for = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    votes_against = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    votes_abstain = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PROPOSED,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("meeting", "resolution_number"),
                name="uq_meeting_resolution_number",
            ),
        ]

    def __str__(self):
        return self.title