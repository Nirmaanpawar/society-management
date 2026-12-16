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


class PaymentAPITests(APITestCase):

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

        self.treasurer1 = User.objects.create_user(username="pay_treas1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.treasurer1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.TREASURER,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="pay_mem1", password="pwd")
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

        self.payment1 = Payment.objects.create(
            unit=self.unit1,
            amount=Decimal("3500.00"),
            payment_date=self.today,
            method=Payment.Method.UPI,
            status=Payment.Status.COMPLETED,
            transaction_reference="UPI-UNIT1-001",
            paid_by_owner=self.owner1,
        )
        self.payment1_b = Payment.objects.create(
            unit=self.unit1_b,
            amount=Decimal("4000.00"),
            payment_date=self.today,
            method=Payment.Method.CASH,
        )
        self.payment2 = Payment.objects.create(
            unit=self.unit2,
            amount=Decimal("2500.00"),
            payment_date=self.today,
            method=Payment.Method.BANK_TRANSFER,
            transaction_reference="NEFT-SOC2-001",
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(self.client.get("/api/payments/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owner_member_reads_own_unit_payments_only_and_cannot_mutate(self):
        self.client.force_authenticate(user=self.member1)

        list_res = self.client.get("/api/payments/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_res.data], [self.payment1.id])
        self.assertEqual(list_res.data[0]["unallocated_amount"], "3500.00")

        self.assertEqual(
            self.client.get(f"/api/payments/{self.payment1_b.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/payments/",
                {
                    "unit": self.unit1.id,
                    "amount": "1000.00",
                    "payment_date": str(self.today),
                    "method": Payment.Method.CASH,
                },
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_treasurer_payment_crud_filtering_and_validations(self):
        self.client.force_authenticate(user=self.treasurer1)

        # Create cash payment without transaction_reference
        res = self.client.post(
            "/api/payments/",
            {
                "unit": self.unit1.id,
                "amount": "1500.00",
                "payment_date": str(self.today),
                "method": Payment.Method.CASH,
                "status": Payment.Status.PENDING,
                "transaction_reference": "",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        created_id = res.data["id"]

        # Duplicate non-empty transaction_reference rejected
        dup_ref = self.client.post(
            "/api/payments/",
            {
                "unit": self.unit1.id,
                "amount": "500.00",
                "payment_date": str(self.today),
                "method": Payment.Method.UPI,
                "transaction_reference": "UPI-UNIT1-001",
            },
        )
        self.assertEqual(dup_ref.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("transaction_reference", dup_ref.data)

        # Non-positive amount rejected
        bad_amt = self.client.post(
            "/api/payments/",
            {
                "unit": self.unit1.id,
                "amount": "0.00",
                "payment_date": str(self.today),
                "method": Payment.Method.CASH,
            },
        )
        self.assertEqual(bad_amt.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("amount", bad_amt.data)

        # Cross-society unit rejected & Society 2 hidden
        cross_res = self.client.post(
            "/api/payments/",
            {
                "unit": self.unit2.id,
                "amount": "500.00",
                "payment_date": str(self.today),
                "method": Payment.Method.UPI,
            },
        )
        self.assertEqual(cross_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.client.get(f"/api/payments/{self.payment2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Filtering by method & status
        filt = self.client.get("/api/payments/?method=CASH&status=PENDING")
        self.assertEqual(filt.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in filt.data], [created_id])

        # Delete unallocated payment
        self.assertEqual(
            self.client.delete(f"/api/payments/{created_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_allocated_payment_protection(self):
        charge = MaintenanceCharge.objects.create(
            unit=self.unit1,
            billing_month=date(2026, 12, 1),
            amount=Decimal("3500.00"),
            due_date=date(2026, 12, 10),
        )
        PaymentAllocation.objects.create(
            payment=self.payment1,
            maintenance_charge=charge,
            amount=Decimal("3000.00"),
        )

        self.client.force_authenticate(user=self.treasurer1)
        detail = self.client.get(f"/api/payments/{self.payment1.id}/")
        self.assertEqual(detail.data["allocated_amount"], "3000.00")
        self.assertEqual(detail.data["unallocated_amount"], "500.00")

        # Cannot reduce payment below allocated amount or cancel/fail allocated payment
        self.assertEqual(
            self.client.patch(f"/api/payments/{self.payment1.id}/", {"amount": "2000.00"}).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/payments/{self.payment1.id}/", {"status": Payment.Status.CANCELLED}
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.delete(f"/api/payments/{self.payment1.id}/").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
