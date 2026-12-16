from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from assets.models import Asset, AssetCategory
from buildings.models import Building
from maintenance.models import Maintenance
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class MemberMaintenanceReportingTests(APITestCase):

    def setUp(self):
        self.today = timezone.localdate()

        # Society 1: Green Valley Society
        self.society1 = Society.objects.create(
            name="Green Valley Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="1 Green Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            contact_phone="1234567890",
        )

        # Society 2: Lake View Society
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
        self.building1 = Building.objects.create(
            name="Tower A",
            address="1 Green Road",
            city="Pune",
            pincode="411001",
            society=self.society1,
        )
        self.building2 = Building.objects.create(
            name="Tower B",
            address="2 Lake Road",
            city="Pune",
            pincode="411002",
            society=self.society2,
        )

        # Asset Category & Assets
        self.category = AssetCategory.objects.create(name="Elevators")
        self.asset_society1 = Asset.objects.create(
            name="Lift 1",
            serial_number="LFT-001",
            status=Asset.Status.ACTIVE,
            building=self.building1,
            category=self.category,
        )
        self.asset_society2 = Asset.objects.create(
            name="Lift 2",
            serial_number="LFT-002",
            status=Asset.Status.ACTIVE,
            building=self.building2,
            category=self.category,
        )

        # Users & Roles
        self.member_user = User.objects.create_user(username="member_rahul", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member_user,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

        self.manager_user = User.objects.create_user(username="manager_vikram", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager_user,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )

        self.tech_user = User.objects.create_user(username="tech_suresh", password="pwd")
        UserSocietyRole.objects.create(
            user=self.tech_user,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.TECHNICIAN,
            start_date=self.today,
        )

        self.other_member = User.objects.create_user(username="other_resident", password="pwd")
        UserSocietyRole.objects.create(
            user=self.other_member,
            society=self.society2,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

    def test_member_can_report_issue_in_own_society(self):
        self.client.force_authenticate(user=self.member_user)
        payload = {
            "asset": self.asset_society1.id,
            "issue_description": "Elevator buttons are unresponsive.",
        }
        response = self.client.post("/api/maintenance/", payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["reported_by"], self.member_user.id)
        self.assertEqual(response.data["status"], "OPEN")
        self.assertIsNone(response.data["assigned_to"])

        ticket = Maintenance.objects.get(id=response.data["id"])
        self.assertEqual(ticket.reported_by, self.member_user)
        self.assertEqual(ticket.asset, self.asset_society1)
        self.assertEqual(ticket.status, "OPEN")
        self.assertIsNone(ticket.assigned_to)

    def test_member_cannot_report_issue_in_other_society(self):
        # Rahul belongs to Society 1, attempts to report on an asset in Society 2
        self.client.force_authenticate(user=self.member_user)
        payload = {
            "asset": self.asset_society2.id,
            "issue_description": "Lake View elevator problem.",
        }
        response = self.client.post("/api/maintenance/", payload)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("asset", response.data)
        self.assertIn("You do not have an active role in this asset's society.", str(response.data["asset"]))

    def test_member_cannot_self_assign_technician_or_set_completed_status(self):
        self.client.force_authenticate(user=self.member_user)
        payload = {
            "asset": self.asset_society1.id,
            "issue_description": "Trying to bypass workflow",
            "status": "COMPLETED",
            "assigned_to": self.tech_user.id,
        }
        response = self.client.post("/api/maintenance/", payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Forbidden fields are stripped for non-managers
        self.assertEqual(response.data["status"], "OPEN")
        self.assertIsNone(response.data["assigned_to"])

    def test_member_can_view_own_reported_tickets(self):
        ticket = Maintenance.objects.create(
            asset=self.asset_society1,
            reported_by=self.member_user,
            issue_description="Broken bulb in hallway",
            status="OPEN",
        )

        self.client.force_authenticate(user=self.member_user)

        # List endpoint should include own ticket
        list_response = self.client.get("/api/maintenance/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        ticket_ids = [item["id"] for item in list_response.data]
        self.assertIn(ticket.id, ticket_ids)

        # Detail endpoint should be accessible
        detail_response = self.client.get(f"/api/maintenance/{ticket.id}/")
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["id"], ticket.id)

    def test_member_cannot_view_tickets_reported_by_other_members(self):
        other_ticket = Maintenance.objects.create(
            asset=self.asset_society1,
            reported_by=self.manager_user,
            issue_description="Manager reported water leakage",
            status="OPEN",
        )

        self.client.force_authenticate(user=self.member_user)

        # List endpoint should NOT include tickets reported by other members
        list_response = self.client.get("/api/maintenance/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        ticket_ids = [item["id"] for item in list_response.data]
        self.assertNotIn(other_ticket.id, ticket_ids)

        # Detail endpoint should return 404 Not Found (filtered out of queryset)
        detail_response = self.client.get(f"/api/maintenance/{other_ticket.id}/")
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_member_cannot_modify_or_delete_maintenance_ticket(self):
        ticket = Maintenance.objects.create(
            asset=self.asset_society1,
            reported_by=self.member_user,
            issue_description="Initial report",
            status="OPEN",
        )

        self.client.force_authenticate(user=self.member_user)

        # Member cannot PATCH ticket
        patch_response = self.client.patch(f"/api/maintenance/{ticket.id}/", {"status": "IN_PROGRESS"})
        self.assertEqual(patch_response.status_code, status.HTTP_403_FORBIDDEN)

        # Member cannot DELETE ticket
        delete_response = self.client.delete(f"/api/maintenance/{ticket.id}/")
        self.assertEqual(delete_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_technician_can_update_status_on_assigned_ticket(self):
        ticket = Maintenance.objects.create(
            asset=self.asset_society1,
            reported_by=self.member_user,
            assigned_to=self.tech_user,
            issue_description="Assigned lift issue",
            status="OPEN",
        )

        self.client.force_authenticate(user=self.tech_user)

        patch_response = self.client.patch(f"/api/maintenance/{ticket.id}/", {"status": "IN_PROGRESS"})
        self.assertEqual(patch_response.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_response.data["status"], "IN_PROGRESS")

        ticket.refresh_from_db()
        self.assertEqual(ticket.status, "IN_PROGRESS")

    def test_technician_cannot_reassign_ticket_to_another_technician(self):
        ticket = Maintenance.objects.create(
            asset=self.asset_society1,
            reported_by=self.member_user,
            assigned_to=self.tech_user,
            issue_description="Assigned lift issue",
            status="OPEN",
        )

        other_tech = User.objects.create_user(username="tech2", password="pwd")
        UserSocietyRole.objects.create(
            user=other_tech,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.TECHNICIAN,
            start_date=self.today,
        )

        self.client.force_authenticate(user=self.tech_user)

        # Technician attempts to reassign ticket to another technician
        patch_response = self.client.patch(f"/api/maintenance/{ticket.id}/", {"assigned_to": other_tech.id})
        self.assertEqual(patch_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("assigned_to", patch_response.data)

    def test_facility_manager_can_assign_technician_and_update_ticket(self):
        ticket = Maintenance.objects.create(
            asset=self.asset_society1,
            reported_by=self.member_user,
            issue_description="Unassigned issue",
            status="OPEN",
        )

        self.client.force_authenticate(user=self.manager_user)

        patch_response = self.client.patch(
            f"/api/maintenance/{ticket.id}/",
            {"assigned_to": self.tech_user.id, "status": "IN_PROGRESS"}
        )
        self.assertEqual(patch_response.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_response.data["assigned_to"], self.tech_user.id)
        self.assertEqual(patch_response.data["status"], "IN_PROGRESS")
