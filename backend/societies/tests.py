import tempfile
from datetime import date

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from assets.models import Asset
from buildings.models import Building, Unit
from maintenance.models import Maintenance
from payment_allocation.models import PaymentAllocation
from resolutions.models import Resolution
from share_certificates.models import ShareCertificate
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class SeedDemoDataCommandTests(TestCase):

    def test_seed_demo_data_populates_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                call_command("seed_demo_data")

                self.assertEqual(Society.objects.count(), 2)
                self.assertEqual(User.objects.count(), 5)
                self.assertEqual(Building.objects.count(), 3)
                self.assertEqual(Unit.objects.count(), 4)
                self.assertEqual(Asset.objects.count(), 3)
                self.assertEqual(Maintenance.objects.count(), 2)
                self.assertEqual(ShareCertificate.objects.count(), 1)
                self.assertEqual(PaymentAllocation.objects.count(), 1)
                self.assertEqual(Resolution.objects.count(), 1)

                # Running the command a second time must not duplicate records
                call_command("seed_demo_data")

                self.assertEqual(Society.objects.count(), 2)
                self.assertEqual(User.objects.count(), 5)
                self.assertEqual(Building.objects.count(), 3)
                self.assertEqual(ShareCertificate.objects.count(), 1)


class SocietyAPITests(APITestCase):

    def setUp(self):
        self.today = timezone.localdate()
        self.society1 = Society.objects.create(
            name="Green Valley Society",
            registration_status=Society.RegistrationStatus.REGISTERED,
            registration_number="MH/PUN/2020/001",
            registration_date=date(2020, 5, 10),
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
            city="Mumbai",
            state="Maharashtra",
            postal_code="400001",
            contact_phone="9820000002",
        )
        self.building1 = Building.objects.create(
            name="Tower A",
            address="1 Green Road",
            city="Pune",
            pincode="411001",
            society=self.society1,
        )

        self.platform_admin = User.objects.create_user(
            username="admin_user", password="pwd", is_platform_admin=True
        )
        self.manager1 = User.objects.create_user(username="manager1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="member1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

    def test_unauthenticated_request_returns_401(self):
        response = self.client.get("/api/societies/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_lists_and_retrieves_only_authorized_societies(self):
        self.client.force_authenticate(user=self.member1)
        list_res = self.client.get("/api/societies/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_res.data], [self.society1.id])
        self.assertEqual(list_res.data[0]["building_count"], 1)

        detail_own = self.client.get(f"/api/societies/{self.society1.id}/")
        self.assertEqual(detail_own.status_code, status.HTTP_200_OK)

        detail_other = self.client.get(f"/api/societies/{self.society2.id}/")
        self.assertEqual(detail_other.status_code, status.HTTP_404_NOT_FOUND)

    def test_non_platform_admin_cannot_create_update_or_delete_society(self):
        self.client.force_authenticate(user=self.manager1)
        payload = {
            "name": "Unauthorized Society",
            "registration_status": Society.RegistrationStatus.NOT_FORMED,
            "address_line1": "9 Road",
            "city": "Pune",
            "state": "Maharashtra",
            "postal_code": "411009",
            "contact_phone": "9820000009",
        }
        self.assertEqual(
            self.client.post("/api/societies/", payload).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(f"/api/societies/{self.society1.id}/", {"city": "Nashik"}).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(f"/api/societies/{self.society1.id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_platform_admin_crud_and_optional_pagination_and_filtering(self):
        self.client.force_authenticate(user=self.platform_admin)

        # Create
        create_res = self.client.post(
            "/api/societies/",
            {
                "name": "Sunrise Residency",
                "registration_status": Society.RegistrationStatus.REGISTERED,
                "registration_number": "MH/PUN/2026/999",
                "registration_date": "2026-01-01",
                "address_line1": "3 Sun Road",
                "city": "Pune",
                "state": "Maharashtra",
                "postal_code": "411003",
                "contact_phone": "9820000003",
            },
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        created_id = create_res.data["id"]

        # Filter by city
        filter_res = self.client.get("/api/societies/?city=Mumbai")
        self.assertEqual(filter_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in filter_res.data], [self.society2.id])

        # Optional pagination when ?page= is passed
        page_res = self.client.get("/api/societies/?page=1&page_size=2")
        self.assertEqual(page_res.status_code, status.HTTP_200_OK)
        self.assertEqual(page_res.data["count"], 3)
        self.assertEqual(len(page_res.data["results"]), 2)

        # Update
        patch_res = self.client.patch(f"/api/societies/{created_id}/", {"contact_phone": "9999999999"})
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["contact_phone"], "9999999999")

        # Delete empty society succeeds
        del_res = self.client.delete(f"/api/societies/{created_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_society_with_buildings_protected(self):
        self.client.force_authenticate(user=self.platform_admin)
        del_res = self.client.delete(f"/api/societies/{self.society1.id}/")
        self.assertEqual(del_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Society.objects.filter(pk=self.society1.id).exists())

    def test_registration_consistency_validation(self):
        self.client.force_authenticate(user=self.platform_admin)

        # REGISTERED without registration_number / date
        bad_reg = self.client.post(
            "/api/societies/",
            {
                "name": "Bad Reg Society",
                "registration_status": Society.RegistrationStatus.REGISTERED,
                "address_line1": "4 Road",
                "city": "Pune",
                "state": "Maharashtra",
                "postal_code": "411004",
                "contact_phone": "9820000004",
            },
        )
        self.assertEqual(bad_reg.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("registration_number", bad_reg.data)

        # NOT_FORMED with registration_number provided
        bad_unformed = self.client.post(
            "/api/societies/",
            {
                "name": "Bad Unformed Society",
                "registration_status": Society.RegistrationStatus.NOT_FORMED,
                "registration_number": "INVALID-123",
                "address_line1": "5 Road",
                "city": "Pune",
                "state": "Maharashtra",
                "postal_code": "411005",
                "contact_phone": "9820000005",
            },
        )
        self.assertEqual(bad_unformed.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("registration_number", bad_unformed.data)
