from datetime import date
from decimal import Decimal

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from buildings.models import Building, Unit
from maintenance_charge.models import MaintenanceCharge
from owners.models import Owner
from ownership.models import Ownership
from payment_allocation.models import PaymentAllocation
from payments.models import Payment
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class MaintenanceChargeAPITests(APITestCase):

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
        self.unit1_b = Unit.objects.create(building=self.bldg1, floor=1, unit_number="102", status=Unit.Status.ACTIVE)
        self.unit2 = Unit.objects.create(building=self.bldg2, floor=2, unit_number="201", status=Unit.Status.ACTIVE)

        self.treasurer1 = User.objects.create_user(username="chg_treas1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.treasurer1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.TREASURER,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="chg_mem1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )
        self.owner1 = Owner.objects.create(full_name="Priya Sharma", phone="9810000001", user=self.member1)
        Ownership.objects.create(
            unit=self.unit1,
            owner=self.owner1,
            is_primary=True,
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )

        self.charge1 = MaintenanceCharge.objects.create(
            unit=self.unit1,
            billing_month=date(2026, 11, 1),
            amount=Decimal("3500.00"),
            due_date=date(2026, 11, 10),
        )
        self.charge1_b = MaintenanceCharge.objects.create(
            unit=self.unit1_b,
            billing_month=date(2026, 11, 1),
            amount=Decimal("4000.00"),
            due_date=date(2026, 11, 10),
        )
        self.charge2 = MaintenanceCharge.objects.create(
            unit=self.unit2,
            billing_month=date(2026, 11, 1),
            amount=Decimal("2500.00"),
            due_date=date(2026, 11, 10),
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(self.client.get("/api/maintenance-charges/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owner_member_reads_own_unit_charges_only_and_cannot_mutate(self):
        self.client.force_authenticate(user=self.member1)

        list_res = self.client.get("/api/maintenance-charges/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_res.data], [self.charge1.id])
        self.assertEqual(list_res.data[0]["balance_due"], "3500.00")

        self.assertEqual(
            self.client.get(f"/api/maintenance-charges/{self.charge1_b.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/maintenance-charges/",
                {
                    "unit": self.unit1.id,
                    "billing_month": "2026-12-01",
                    "amount": "3500.00",
                    "due_date": "2026-12-10",
                },
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_treasurer_crud_validation_and_allocation_protection(self):
        self.client.force_authenticate(user=self.treasurer1)

        # Create valid charge
        res = self.client.post(
            "/api/maintenance-charges/",
            {
                "unit": self.unit1.id,
                "billing_month": "2026-12-01",
                "amount": "3600.00",
                "due_date": "2026-12-10",
                "remarks": "December bill",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        created_id = res.data["id"]

        # Invalid day of billing_month rejected
        bad_day = self.client.post(
            "/api/maintenance-charges/",
            {
                "unit": self.unit1.id,
                "billing_month": "2026-10-15",
                "amount": "3500.00",
                "due_date": "2026-10-20",
            },
        )
        self.assertEqual(bad_day.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("billing_month", bad_day.data)

        # Duplicate (unit, billing_month) rejected
        dup_res = self.client.post(
            "/api/maintenance-charges/",
            {
                "unit": self.unit1.id,
                "billing_month": "2026-12-01",
                "amount": "3600.00",
                "due_date": "2026-12-10",
            },
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Cross-society rejected
        cross_res = self.client.post(
            "/api/maintenance-charges/",
            {
                "unit": self.unit2.id,
                "billing_month": "2026-12-01",
                "amount": "2500.00",
                "due_date": "2026-12-10",
            },
        )
        self.assertEqual(cross_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.client.get(f"/api/maintenance-charges/{self.charge2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Delete unallocated charge succeeds
        self.assertEqual(
            self.client.delete(f"/api/maintenance-charges/{created_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

        # Allocate payment to charge1 -> cannot reduce below allocated or delete
        payment = Payment.objects.create(
            unit=self.unit1,
            amount=Decimal("2000.00"),
            payment_date=self.today,
            method=Payment.Method.UPI,
            transaction_reference="CHG-ALLOC-001",
        )
        PaymentAllocation.objects.create(
            payment=payment,
            maintenance_charge=self.charge1,
            amount=Decimal("2000.00"),
        )
        detail_res = self.client.get(f"/api/maintenance-charges/{self.charge1.id}/")
        self.assertEqual(detail_res.data["allocated_amount"], "2000.00")
        self.assertEqual(detail_res.data["balance_due"], "1500.00")

        shrink_res = self.client.patch(
            f"/api/maintenance-charges/{self.charge1.id}/",
            {"amount": "1000.00"},
        )
        self.assertEqual(shrink_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.client.delete(f"/api/maintenance-charges/{self.charge1.id}/").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
