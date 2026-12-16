from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class UserSocietyRoleAPITests(APITestCase):

    def setUp(self):
        self.today = timezone.localdate()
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

        self.platform_admin = User.objects.create_user(
            username="admin_user", password="pwd", is_platform_admin=True
        )
        self.manager1 = User.objects.create_user(username="manager1", password="pwd")
        self.manager1_role = UserSocietyRole.objects.create(
            user=self.manager1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )
        self.target_user = User.objects.create_user(username="tech_candidate", password="pwd")
        self.member1 = User.objects.create_user(username="member1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )
        self.other_role = UserSocietyRole.objects.create(
            user=self.target_user,
            society=self.society2,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(
            self.client.get("/api/user-society-roles/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_member_cannot_list_or_assign_roles(self):
        self.client.force_authenticate(user=self.member1)
        self.assertEqual(
            self.client.get("/api/user-society-roles/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                "/api/user-society-roles/",
                {
                    "user": self.target_user.id,
                    "society": self.society1.id,
                    "role": UserSocietyRole.RoleChoices.MEMBER,
                    "start_date": str(self.today),
                },
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_manager_can_assign_operational_role_only_in_own_society(self):
        self.client.force_authenticate(user=self.manager1)

        # Operational role in own society succeeds
        res = self.client.post(
            "/api/user-society-roles/",
            {
                "user": self.target_user.id,
                "society": self.society1.id,
                "role": UserSocietyRole.RoleChoices.TECHNICIAN,
                "start_date": str(self.today),
            },
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        # Manager cannot escalate to FACILITY_MANAGER or CHAIRMAN
        escalate_res = self.client.post(
            "/api/user-society-roles/",
            {
                "user": self.target_user.id,
                "society": self.society1.id,
                "role": UserSocietyRole.RoleChoices.FACILITY_MANAGER,
                "start_date": str(self.today),
            },
        )
        self.assertEqual(escalate_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("role", escalate_res.data)

        # Manager cannot assign roles in Society 2
        cross_res = self.client.post(
            "/api/user-society-roles/",
            {
                "user": self.target_user.id,
                "society": self.society2.id,
                "role": UserSocietyRole.RoleChoices.MEMBER,
                "start_date": str(self.today),
            },
        )
        self.assertEqual(cross_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("society", cross_res.data)

        # List excludes Society 2 role
        list_res = self.client.get("/api/user-society-roles/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        returned_ids = [item["id"] for item in list_res.data]
        self.assertNotIn(self.other_role.id, returned_ids)

    def test_invalid_date_order_rejected_and_admin_can_assign_any_role(self):
        self.client.force_authenticate(user=self.platform_admin)

        bad_dates = self.client.post(
            "/api/user-society-roles/",
            {
                "user": self.target_user.id,
                "society": self.society1.id,
                "role": UserSocietyRole.RoleChoices.CHAIRMAN,
                "start_date": str(self.today),
                "end_date": str(self.today - timedelta(days=1)),
            },
        )
        self.assertEqual(bad_dates.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("end_date", bad_dates.data)

        ok_res = self.client.post(
            "/api/user-society-roles/",
            {
                "user": self.target_user.id,
                "society": self.society1.id,
                "role": UserSocietyRole.RoleChoices.CHAIRMAN,
                "start_date": str(self.today),
            },
        )
        self.assertEqual(ok_res.status_code, status.HTTP_201_CREATED)
        role_id = ok_res.data["id"]

        # Update & delete
        patch_res = self.client.patch(
            f"/api/user-society-roles/{role_id}/",
            {"end_date": str(self.today + timedelta(days=30))},
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.delete(f"/api/user-society-roles/{role_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )
