from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from meetings.models import Meeting
from resolutions.models import Resolution
from societies.models import Society
from user_society_roles.models import UserSocietyRole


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


class ResolutionAPITests(APITestCase):

    def setUp(self):
        self.today = timezone.localdate()
        self.now = timezone.now()
        self.society1 = Society.objects.create(
            name="Green Valley Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="1 Green Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            contact_phone="9820000001",
        )
        self.society2 = Society.objects.create(
            name="Lake View Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="2 Lake Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411002",
            contact_phone="9820000002",
        )

        self.chairman1 = User.objects.create_user(username="res_chair1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.chairman1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.CHAIRMAN,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="res_mem1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

        self.meeting1 = Meeting.objects.create(
            society=self.society1,
            meeting_type=Meeting.MeetingType.AGM,
            title="Green Valley AGM",
            scheduled_at=self.now + timedelta(days=10),
        )
        self.meeting1_b = Meeting.objects.create(
            society=self.society1,
            meeting_type=Meeting.MeetingType.COMMITTEE,
            title="Green Valley Committee",
            scheduled_at=self.now + timedelta(days=12),
        )
        self.cancelled_meeting = Meeting.objects.create(
            society=self.society1,
            meeting_type=Meeting.MeetingType.EGM,
            title="Cancelled EGM",
            scheduled_at=self.now + timedelta(days=15),
            status=Meeting.Status.CANCELLED,
        )
        self.meeting2 = Meeting.objects.create(
            society=self.society2,
            meeting_type=Meeting.MeetingType.AGM,
            title="Lake View AGM",
            scheduled_at=self.now + timedelta(days=10),
        )

        self.res1 = Resolution.objects.create(
            meeting=self.meeting1,
            resolution_number="RES-01",
            title="Lift Modernization",
            votes_for=42,
            votes_against=3,
            votes_abstain=1,
            status=Resolution.Status.APPROVED,
        )
        self.res2 = Resolution.objects.create(
            meeting=self.meeting2,
            resolution_number="RES-01",
            title="Lake View Pump Replacement",
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(self.client.get("/api/resolutions/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_member_reads_own_society_resolutions_and_cannot_mutate(self):
        self.client.force_authenticate(user=self.member1)

        list_res = self.client.get("/api/resolutions/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_res.data], [self.res1.id])

        self.assertEqual(
            self.client.get(f"/api/resolutions/{self.res2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/resolutions/",
                {
                    "meeting": self.meeting1.id,
                    "resolution_number": "RES-02",
                    "title": "Unauthorized Proposal",
                },
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_chairman_crud_duplicate_number_cancelled_meeting_and_isolation(self):
        self.client.force_authenticate(user=self.chairman1)

        # Create resolution in meeting1_b using same resolution_number RES-01 (allowed across meetings)
        create_res = self.client.post(
            "/api/resolutions/",
            {
                "meeting": self.meeting1_b.id,
                "resolution_number": "RES-01",
                "title": "Approve Security Roster",
            },
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        created_id = create_res.data["id"]

        # Duplicate resolution_number in same meeting rejected
        dup_res = self.client.post(
            "/api/resolutions/",
            {
                "meeting": self.meeting1.id,
                "resolution_number": "RES-01",
                "title": "Duplicate",
            },
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)
        dup_error = str(dup_res.data)
        self.assertTrue(
            "meeting, resolution_number must make a unique set" in dup_error or "already exists" in dup_error,
            f"Expected uniqueness error, got: {dup_res.data}",
        )

        # Cancelled meeting rejected
        cancelled_res = self.client.post(
            "/api/resolutions/",
            {
                "meeting": self.cancelled_meeting.id,
                "resolution_number": "RES-99",
                "title": "Cannot Add",
            },
        )
        self.assertEqual(cancelled_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("meeting", cancelled_res.data)

        # Cross-society blocked
        cross_res = self.client.post(
            "/api/resolutions/",
            {
                "meeting": self.meeting2.id,
                "resolution_number": "RES-99",
                "title": "Cross Society",
            },
        )
        self.assertEqual(cross_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.client.get(f"/api/resolutions/{self.res2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Update & filter & delete
        patch_res = self.client.patch(
            f"/api/resolutions/{created_id}/",
            {"status": Resolution.Status.APPROVED, "votes_for": 8},
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["status"], Resolution.Status.APPROVED)

        filt_res = self.client.get(f"/api/resolutions/?meeting={self.meeting1_b.id}")
        self.assertEqual([item["id"] for item in filt_res.data], [created_id])

        self.assertEqual(
            self.client.delete(f"/api/resolutions/{created_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

