from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from meetings.models import Meeting
from resolutions.models import Resolution
from societies.models import Society


class MeetingAndResolutionModelTests(TestCase):

    def setUp(self):
        self.society = Society.objects.create(
            name="Green Valley Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="1 Green Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            contact_phone="9820000001",
        )
        self.meeting = Meeting.objects.create(
            society=self.society,
            meeting_type=Meeting.MeetingType.AGM,
            title="Annual General Meeting 2026",
            scheduled_at=timezone.now(),
        )

    def test_defaults_uniqueness_and_protect_constraints(self):
        self.assertEqual(self.meeting.status, Meeting.Status.SCHEDULED)

        res = Resolution.objects.create(
            meeting=self.meeting,
            resolution_number="RES-01",
            title="Approve Elevator AMC",
        )
        self.assertEqual(res.status, Resolution.Status.PROPOSED)

        # Duplicate resolution_number in the same meeting fails
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Resolution.objects.create(
                    meeting=self.meeting,
                    resolution_number="RES-01",
                    title="Duplicate Number",
                )

        # Deleting meeting with resolutions is blocked by PROTECT
        with self.assertRaises(ProtectedError):
            self.meeting.delete()
