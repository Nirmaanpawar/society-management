from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from buildings.models import Building, Unit
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class BuildingAuthorizationTests(APITestCase):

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

        # Users
        self.manager_society1 = User.objects.create_user(username="manager_vikram", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager_society1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )

        self.manager_society2 = User.objects.create_user(username="manager_rohit", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager_society2,
            society=self.society2,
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

        self.platform_admin = User.objects.create_user(
            username="admin_super", password="pwd", is_platform_admin=True
        )

    def test_member_can_list_buildings_in_own_society_only(self):
        self.client.force_authenticate(user=self.member_society1)
        response = self.client.get("/api/buildings/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        building_ids = [item["id"] for item in response.data]
        self.assertIn(self.building_society1.id, building_ids)
        self.assertNotIn(self.building_society2.id, building_ids)

    def test_member_can_retrieve_building_detail_in_own_society(self):
        self.client.force_authenticate(user=self.member_society1)
        response = self.client.get(f"/api/buildings/{self.building_society1.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Tower A")

    def test_member_cannot_retrieve_building_detail_from_other_society(self):
        self.client.force_authenticate(user=self.member_society1)
        response = self.client.get(f"/api/buildings/{self.building_society2.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_member_cannot_create_building(self):
        self.client.force_authenticate(user=self.member_society1)
        payload = {
            "name": "Tower C",
            "address": "1 Green Road",
            "city": "Pune",
            "pincode": "411001",
            "society": self.society1.id,
        }
        response = self.client.post("/api/buildings/", payload)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_member_cannot_update_or_delete_building(self):
        self.client.force_authenticate(user=self.member_society1)

        patch_response = self.client.patch(f"/api/buildings/{self.building_society1.id}/", {"name": "New Name"})
        self.assertEqual(patch_response.status_code, status.HTTP_403_FORBIDDEN)

        delete_response = self.client.delete(f"/api/buildings/{self.building_society1.id}/")
        self.assertEqual(delete_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_facility_manager_can_create_building_in_own_society(self):
        self.client.force_authenticate(user=self.manager_society1)
        payload = {
            "name": "Tower C",
            "address": "1 Green Road",
            "city": "Pune",
            "pincode": "411001",
            "society": self.society1.id,
            "manager": self.manager_society1.id,
        }
        response = self.client.post("/api/buildings/", payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Tower C")

    def test_facility_manager_cannot_create_building_in_unauthorized_society(self):
        # Manager of Society 1 attempts to create a building in Society 2
        self.client.force_authenticate(user=self.manager_society1)
        payload = {
            "name": "Rogue Tower",
            "address": "2 Lake Road",
            "city": "Pune",
            "pincode": "411002",
            "society": self.society2.id,
        }
        response = self.client.post("/api/buildings/", payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("society", response.data)
        self.assertIn("You cannot manage this society.", str(response.data["society"]))

    def test_facility_manager_cannot_assign_non_manager_user(self):
        self.client.force_authenticate(user=self.manager_society1)
        payload = {
            "name": "Tower D",
            "address": "1 Green Road",
            "city": "Pune",
            "pincode": "411001",
            "society": self.society1.id,
            "manager": self.member_society1.id,  # Rahul is only a MEMBER!
        }
        response = self.client.post("/api/buildings/", payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("manager", response.data)
        self.assertIn("The manager must have an active manager role in this society.", str(response.data["manager"]))

    def test_duplicate_building_name_in_same_society_rejected(self):
        self.client.force_authenticate(user=self.manager_society1)
        payload = {
            "name": "Tower A",  # Already exists in Society 1
            "address": "1 Green Road",
            "city": "Pune",
            "pincode": "411001",
            "society": self.society1.id,
        }
        response = self.client.post("/api/buildings/", payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        error_content = str(response.data)
        self.assertTrue(
            "society, name must make a unique set" in error_content or "already exists" in error_content,
            f"Expected uniqueness error, got: {response.data}",
        )

    def test_same_building_name_in_different_societies_allowed(self):
        # "Tower B" already exists in Society 2, creating "Tower B" in Society 1 is allowed
        self.client.force_authenticate(user=self.manager_society1)
        payload = {
            "name": "Tower B",
            "address": "1 Green Road",
            "city": "Pune",
            "pincode": "411001",
            "society": self.society1.id,
        }
        response = self.client.post("/api/buildings/", payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_platform_admin_can_manage_any_building(self):
        self.client.force_authenticate(user=self.platform_admin)

        # Platform admin lists buildings across all societies:
        list_response = self.client.get("/api/buildings/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        building_ids = [item["id"] for item in list_response.data]
        self.assertIn(self.building_society1.id, building_ids)
        self.assertIn(self.building_society2.id, building_ids)

        # Platform admin can update a building in Society 2:
        patch_response = self.client.patch(
            f"/api/buildings/{self.building_society2.id}/",
            {"name": "Tower B Renovated"}
        )
        self.assertEqual(patch_response.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_response.data["name"], "Tower B Renovated")


class UnitAuthorizationTests(APITestCase):

    def setUp(self):
        self.today = timezone.localdate()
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
        self.building1 = Building.objects.create(
            name="Tower A", address="1 Green Road", city="Pune", pincode="411001", society=self.society1
        )
        self.building1_b = Building.objects.create(
            name="Tower B", address="1 Green Road", city="Pune", pincode="411001", society=self.society1
        )
        self.building2 = Building.objects.create(
            name="Lake Tower", address="2 Lake Road", city="Pune", pincode="411002", society=self.society2
        )

        self.unit1 = Unit.objects.create(
            building=self.building1,
            floor=1,
            unit_number="101",
            configuration="2BHK",
            status=Unit.Status.ACTIVE,
            area_sqft="1150.00",
        )
        self.unit2 = Unit.objects.create(
            building=self.building2,
            floor=2,
            unit_number="201",
            status=Unit.Status.ACTIVE,
        )

        self.manager1 = User.objects.create_user(username="unit_mgr1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="unit_member1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(self.client.get("/api/units/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_member_reads_own_society_units_only_and_cannot_mutate(self):
        self.client.force_authenticate(user=self.member1)

        res = self.client.get(f"/api/units/?building={self.building1.id}")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in res.data], [self.unit1.id])
        self.assertEqual(res.data[0]["configuration"], "2BHK")

        self.assertEqual(
            self.client.get(f"/api/units/{self.unit2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/units/",
                {
                    "building": self.building1.id,
                    "floor": 1,
                    "unit_number": "102",
                    "status": Unit.Status.ACTIVE,
                },
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_manager_unit_crud_and_cross_society_isolation(self):
        self.client.force_authenticate(user=self.manager1)

        # Create valid unit
        create_res = self.client.post(
            "/api/units/",
            {
                "building": self.building1.id,
                "floor": 2,
                "unit_number": "201",
                "configuration": "3BHK",
                "status": Unit.Status.ACTIVE,
                "area_sqft": "1450.00",
            },
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        unit_id = create_res.data["id"]

        # Same unit_number in another building of the same society allowed
        other_bldg_res = self.client.post(
            "/api/units/",
            {
                "building": self.building1_b.id,
                "floor": 2,
                "unit_number": "201",
                "status": Unit.Status.ACTIVE,
            },
        )
        self.assertEqual(other_bldg_res.status_code, status.HTTP_201_CREATED)

        # Partial update
        patch_res = self.client.patch(f"/api/units/{unit_id}/", {"area_sqft": "1500.00"})
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["area_sqft"], "1500.00")

        # Cross-society unit creation rejected
        cross_res = self.client.post(
            "/api/units/",
            {
                "building": self.building2.id,
                "floor": 3,
                "unit_number": "301",
                "status": Unit.Status.ACTIVE,
            },
        )
        self.assertEqual(cross_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Delete unit
        del_res = self.client.delete(f"/api/units/{unit_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

    def test_duplicate_unit_and_invalid_floor_or_area_rejected(self):
        self.client.force_authenticate(user=self.manager1)

        dup_res = self.client.post(
            "/api/units/",
            {
                "building": self.building1.id,
                "floor": 1,
                "unit_number": "101",
                "status": Unit.Status.ACTIVE,
            },
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        bad_floor = self.client.post(
            "/api/units/",
            {
                "building": self.building1.id,
                "floor": 0,
                "unit_number": "001",
                "status": Unit.Status.ACTIVE,
            },
        )
        self.assertEqual(bad_floor.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("floor", bad_floor.data)

        bad_area = self.client.post(
            "/api/units/",
            {
                "building": self.building1.id,
                "floor": 1,
                "unit_number": "105",
                "status": Unit.Status.ACTIVE,
                "area_sqft": "-10.00",
            },
        )
        self.assertEqual(bad_area.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("area_sqft", bad_area.data)

    def test_delete_building_with_units_protected(self):
        self.client.force_authenticate(user=self.manager1)
        res = self.client.delete(f"/api/buildings/{self.building1.id}/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Building.objects.filter(pk=self.building1.id).exists())
