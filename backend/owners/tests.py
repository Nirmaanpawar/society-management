from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from buildings.models import Building, Unit
from owners.models import Owner
from ownership.models import Ownership
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class OwnerAPITests(APITestCase):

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
        self.bldg1 = Building.objects.create(
            name="Tower A", address="1 Green Road", city="Pune", pincode="411001", society=self.society1
        )
        self.bldg2 = Building.objects.create(
            name="Lake Tower", address="2 Lake Road", city="Pune", pincode="411002", society=self.society2
        )
        self.unit1 = Unit.objects.create(building=self.bldg1, floor=1, unit_number="101", status=Unit.Status.ACTIVE)
        self.unit2 = Unit.objects.create(building=self.bldg2, floor=2, unit_number="201", status=Unit.Status.ACTIVE)

        self.platform_admin = User.objects.create_user(username="admin_owner", password="pwd", is_platform_admin=True)
        self.manager1 = User.objects.create_user(username="mgr_owner1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="mem_owner1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )
        self.user2 = User.objects.create_user(username="mem_owner2", password="pwd")
        UserSocietyRole.objects.create(
            user=self.user2,
            society=self.society2,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

        self.owner1 = Owner.objects.create(
            full_name="Priya Sharma", phone="9810000001", email="priya@example.com", user=self.member1
        )
        Ownership.objects.create(
            unit=self.unit1,
            owner=self.owner1,
            is_primary=True,
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )

        self.owner2 = Owner.objects.create(
            full_name="Rohit Verma", phone="9810000002", email="rohit@example.com", user=self.user2
        )
        Ownership.objects.create(
            unit=self.unit2,
            owner=self.owner2,
            is_primary=True,
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(self.client.get("/api/owners/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_member_reads_only_own_owner_profile_and_cannot_mutate(self):
        self.client.force_authenticate(user=self.member1)

        list_res = self.client.get("/api/owners/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_res.data], [self.owner1.id])

        self.assertEqual(
            self.client.get(f"/api/owners/{self.owner2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/owners/",
                {"full_name": "Unauthorized Owner", "phone": "9999999999"},
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(f"/api/owners/{self.owner1.id}/", {"full_name": "Hacked"}).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_manager_scoped_owner_crud_and_validations(self):
        self.client.force_authenticate(user=self.manager1)

        # Sees only Society 1 owner
        list_res = self.client.get("/api/owners/?search=Priya")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_res.data], [self.owner1.id])
        self.assertEqual(list_res.data[0]["unit_ids"], [self.unit1.id])

        # Cross-society owner is hidden
        self.assertEqual(
            self.client.get(f"/api/owners/{self.owner2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Create unlinked owner succeeds
        create_res = self.client.post(
            "/api/owners/",
            {"full_name": "Co-Owner Kiran", "phone": "9810000099"},
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)

        # Linking an owner to a user in Society 2 rejected
        bad_user_res = self.client.post(
            "/api/owners/",
            {"full_name": "Cross User", "phone": "9810000088", "user": self.user2.id},
        )
        self.assertEqual(bad_user_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("user", bad_user_res.data)

        # Duplicate user profile rejected
        dup_user_res = self.client.post(
            "/api/owners/",
            {"full_name": "Duplicate Link", "phone": "9810000077", "user": self.member1.id},
        )
        self.assertEqual(dup_user_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("user", dup_user_res.data)

        # Manager can update Society 1 owner
        patch_res = self.client.patch(f"/api/owners/{self.owner1.id}/", {"email": "newpriya@example.com"})
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["email"], "newpriya@example.com")

        # Deleting owner referenced by Ownership returns 400 (PROTECT)
        del_protected = self.client.delete(f"/api/owners/{self.owner1.id}/")
        self.assertEqual(del_protected.status_code, status.HTTP_400_BAD_REQUEST)

    def test_platform_admin_can_delete_unlinked_owner(self):
        unlinked = Owner.objects.create(full_name="Temp Owner", phone="9000000000")
        self.client.force_authenticate(user=self.platform_admin)
        del_res = self.client.delete(f"/api/owners/{unlinked.id}/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
