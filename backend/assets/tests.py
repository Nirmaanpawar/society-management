from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from assets.models import Asset, AssetCategory
from buildings.models import Building
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class AssetAuthorizationTests(APITestCase):

    def setUp(self):
        self.today = timezone.localdate()

        # Societies
        self.society1 = Society.objects.create(
            name="Green Valley Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="1 Green Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            contact_phone="1234567890",
        )
        self.society2 = Society.objects.create(
            name="Lake View Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="2 Lake Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411002",
            contact_phone="1234567890",
        )

        # Buildings
        self.building_society1 = Building.objects.create(
            name="Tower A",
            address="1 Green Road",
            city="Pune",
            pincode="411001",
            society=self.society1,
        )
        self.building_society2 = Building.objects.create(
            name="Tower B",
            address="2 Lake Road",
            city="Pune",
            pincode="411002",
            society=self.society2,
        )

        # Category
        self.category = AssetCategory.objects.create(name="Electrical")

        # Assets
        self.asset1 = Asset.objects.create(
            name="Generator 1",
            serial_number="GEN-001",
            status=Asset.Status.ACTIVE,
            building=self.building_society1,
            category=self.category,
        )
        self.asset2 = Asset.objects.create(
            name="Generator 2",
            serial_number="GEN-002",
            status=Asset.Status.ACTIVE,
            building=self.building_society2,
            category=self.category,
        )

        # Users
        self.tech_society1 = User.objects.create_user(username="tech_suresh", password="pwd")
        UserSocietyRole.objects.create(
            user=self.tech_society1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.TECHNICIAN,
            start_date=self.today,
        )

        self.tech_society2 = User.objects.create_user(username="tech_ramesh", password="pwd")
        UserSocietyRole.objects.create(
            user=self.tech_society2,
            society=self.society2,
            role=UserSocietyRole.RoleChoices.TECHNICIAN,
            start_date=self.today,
        )

        self.manager_society1 = User.objects.create_user(username="manager_vikram", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager_society1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )

        self.member_society1 = User.objects.create_user(username="member_rahul", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member_society1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

        self.unassigned_user = User.objects.create_user(username="stranger", password="pwd")

    def test_technician_can_list_assets_in_own_society(self):
        self.client.force_authenticate(user=self.tech_society1)
        response = self.client.get("/api/assets/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        asset_ids = [item["id"] for item in response.data]
        self.assertIn(self.asset1.id, asset_ids)
        self.assertNotIn(self.asset2.id, asset_ids)

    def test_technician_can_retrieve_asset_detail_in_own_society(self):
        self.client.force_authenticate(user=self.tech_society1)
        response = self.client.get(f"/api/assets/{self.asset1.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Generator 1")

    def test_technician_cannot_retrieve_asset_detail_from_other_society(self):
        self.client.force_authenticate(user=self.tech_society1)
        response = self.client.get(f"/api/assets/{self.asset2.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_technician_cannot_create_asset(self):
        self.client.force_authenticate(user=self.tech_society1)
        payload = {
            "name": "New Generator",
            "category": self.category.id,
            "serial_number": "GEN-NEW",
            "status": "ACTIVE",
            "building": self.building_society1.id,
        }
        response = self.client.post("/api/assets/", payload)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_technician_cannot_update_or_delete_asset(self):
        self.client.force_authenticate(user=self.tech_society1)

        patch_response = self.client.patch(f"/api/assets/{self.asset1.id}/", {"status": "OUT_OF_SERVICE"})
        self.assertEqual(patch_response.status_code, status.HTTP_403_FORBIDDEN)

        delete_response = self.client.delete(f"/api/assets/{self.asset1.id}/")
        self.assertEqual(delete_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_facility_manager_can_create_and_update_asset(self):
        self.client.force_authenticate(user=self.manager_society1)
        payload = {
            "name": "Transformer A",
            "category": self.category.id,
            "serial_number": "TRF-001",
            "status": "ACTIVE",
            "building": self.building_society1.id,
            "assigned_to": self.tech_society1.id,
        }
        create_response = self.client.post("/api/assets/", payload)
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        new_asset_id = create_response.data["id"]

        patch_response = self.client.patch(
            f"/api/assets/{new_asset_id}/",
            {"status": "UNDER_MAINTENANCE"}
        )
        self.assertEqual(patch_response.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_response.data["status"], "UNDER_MAINTENANCE")

    def test_manager_cannot_create_asset_in_unauthorized_society(self):
        self.client.force_authenticate(user=self.manager_society1)
        payload = {
            "name": "Rogue Asset",
            "category": self.category.id,
            "serial_number": "ROGUE-001",
            "status": "ACTIVE",
            "building": self.building_society2.id,
        }
        response = self.client.post("/api/assets/", payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("building", response.data)
        self.assertIn("You cannot manage this society.", str(response.data["building"]))

    def test_manager_cannot_assign_technician_from_another_society(self):
        self.client.force_authenticate(user=self.manager_society1)
        payload = {
            "name": "Water Pump 1",
            "category": self.category.id,
            "serial_number": "PUMP-001",
            "status": "ACTIVE",
            "building": self.building_society1.id,
            "assigned_to": self.tech_society2.id,  # Technician from Society 2!
        }
        response = self.client.post("/api/assets/", payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("assigned_to", response.data)
        self.assertIn("The user is not an active technician in this society.", str(response.data["assigned_to"]))

    def test_member_can_read_assets_in_own_society_for_dropdown(self):
        self.client.force_authenticate(user=self.member_society1)

        # Member can query assets in their own society:
        response = self.client.get(f"/api/assets/?building={self.building_society1.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        asset_ids = [item["id"] for item in response.data]
        self.assertIn(self.asset1.id, asset_ids)

        # Member cannot create asset:
        post_response = self.client.post("/api/assets/", {"name": "Test"})
        self.assertEqual(post_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unassigned_user_cannot_see_any_assets(self):
        self.client.force_authenticate(user=self.unassigned_user)
        response = self.client.get("/api/assets/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])
