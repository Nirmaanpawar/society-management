from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from meetings.models import Meeting
from resolutions.models import Resolution
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class MeetingAPITests(APITestCase):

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

        self.secretary1 = User.objects.create_user(username="mtg_sec1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.secretary1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.SECRETARY,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="mtg_mem1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )
        self.treasurer1 = User.objects.create_user(username="mtg_treas1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.treasurer1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.TREASURER,
            start_date=self.today,
        )

        self.meeting1 = Meeting.objects.create(
            society=self.society1,
            meeting_type=Meeting.MeetingType.AGM,
            title="Annual General Meeting 2026",
            scheduled_at=self.now + timedelta(days=15),
            notice_date=self.today,
            venue="Clubhouse",
        )
        self.meeting2 = Meeting.objects.create(
            society=self.society2,
            meeting_type=Meeting.MeetingType.COMMITTEE,
            title="Lake View Committee",
            scheduled_at=self.now + timedelta(days=10),
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(self.client.get("/api/meetings/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_member_and_treasurer_read_own_society_meetings_and_cannot_mutate(self):
        self.client.force_authenticate(user=self.member1)

        list_res = self.client.get("/api/meetings/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_res.data], [self.meeting1.id])

        self.assertEqual(
            self.client.get(f"/api/meetings/{self.meeting2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/meetings/",
                {
                    "society": self.society1.id,
                    "meeting_type": Meeting.MeetingType.EGM,
                    "title": "Unauthorized Meeting",
                    "scheduled_at": (self.now + timedelta(days=7)).isoformat(),
                },
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Treasurer is financial, not governance -> cannot modify meetings
        self.client.force_authenticate(user=self.treasurer1)
        self.assertEqual(
            self.client.patch(f"/api/meetings/{self.meeting1.id}/", {"venue": "Poolside"}).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_secretary_crud_filtering_and_cross_society_blocked(self):
        self.client.force_authenticate(user=self.secretary1)

        create_res = self.client.post(
            "/api/meetings/",
            {
                "society": self.society1.id,
                "meeting_type": Meeting.MeetingType.COMMITTEE,
                "title": "Security Review",
                "scheduled_at": (self.now + timedelta(days=7)).isoformat(),
                "notice_date": str(self.today),
                "quorum_required": 5,
            },
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        created_id = create_res.data["id"]

        # Filter by meeting_type
        filt_res = self.client.get("/api/meetings/?meeting_type=COMMITTEE")
        self.assertEqual(filt_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in filt_res.data], [created_id])

        # Update
        patch_res = self.client.patch(
            f"/api/meetings/{created_id}/", {"status": Meeting.Status.COMPLETED}
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["status"], Meeting.Status.COMPLETED)

        # Cross-society rejected
        cross_res = self.client.post(
            "/api/meetings/",
            {
                "society": self.society2.id,
                "meeting_type": Meeting.MeetingType.AGM,
                "title": "Cross Society Meeting",
                "scheduled_at": (self.now + timedelta(days=10)).isoformat(),
            },
        )
        self.assertEqual(cross_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.client.get(f"/api/meetings/{self.meeting2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Delete meeting without resolutions succeeds
        self.assertEqual(
            self.client.delete(f"/api/meetings/{created_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_notice_date_after_scheduled_date_and_protected_delete(self):
        self.client.force_authenticate(user=self.secretary1)

        bad_notice = self.client.post(
            "/api/meetings/",
            {
                "society": self.society1.id,
                "meeting_type": Meeting.MeetingType.EGM,
                "title": "Invalid Notice Meeting",
                "scheduled_at": (self.now + timedelta(days=2)).isoformat(),
                "notice_date": str(self.today + timedelta(days=10)),
            },
        )
        self.assertEqual(bad_notice.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("notice_date", bad_notice.data)

        Resolution.objects.create(
            meeting=self.meeting1,
            resolution_number="RES-LOCK-01",
            title="Solar Contract",
        )
        del_protected = self.client.delete(f"/api/meetings/{self.meeting1.id}/")
        self.assertEqual(del_protected.status_code, status.HTTP_400_BAD_REQUEST)
