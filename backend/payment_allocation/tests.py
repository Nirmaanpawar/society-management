from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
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


class PaymentAndAllocationModelTests(TestCase):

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
        self.building = Building.objects.create(
            name="Tower A",
            address="1 Green Road",
            city="Pune",
            pincode="411001",
            society=self.society,
        )
        self.unit1 = Unit.objects.create(
            building=self.building, floor=1, unit_number="101", status=Unit.Status.ACTIVE
        )
        self.unit2 = Unit.objects.create(
            building=self.building, floor=1, unit_number="102", status=Unit.Status.ACTIVE
        )
        self.charge1 = MaintenanceCharge.objects.create(
            unit=self.unit1,
            billing_month=date(2026, 12, 1),
            amount=Decimal("3500.00"),
            due_date=date(2026, 12, 10),
        )
        self.charge_unit2 = MaintenanceCharge.objects.create(
            unit=self.unit2,
            billing_month=date(2026, 12, 1),
            amount=Decimal("3500.00"),
            due_date=date(2026, 12, 10),
        )

    def test_payment_default_status_and_allocation_validations(self):
        payment1 = Payment.objects.create(
            unit=self.unit1,
            amount=Decimal("2000.00"),
            payment_date=date(2026, 12, 5),
            method=Payment.Method.UPI,
            transaction_reference="TXN-001",
        )
        self.assertEqual(payment1.status, Payment.Status.COMPLETED)

        alloc1 = PaymentAllocation(
            payment=payment1,
            maintenance_charge=self.charge1,
            amount=Decimal("2000.00"),
        )
        alloc1.full_clean()
        alloc1.save()

        # Second payment exceeding remaining charge amount must fail clean()
        payment2 = Payment.objects.create(
            unit=self.unit1,
            amount=Decimal("2000.00"),
            payment_date=date(2026, 12, 6),
            method=Payment.Method.UPI,
            transaction_reference="TXN-002",
        )
        over_charge_alloc = PaymentAllocation(
            payment=payment2,
            maintenance_charge=self.charge1,
            amount=Decimal("1600.00"),
        )
        with self.assertRaises(ValidationError):
            over_charge_alloc.full_clean()

        # Cross-unit allocation must fail clean()
        cross_unit_alloc = PaymentAllocation(
            payment=payment2,
            maintenance_charge=self.charge_unit2,
            amount=Decimal("1000.00"),
        )
        with self.assertRaises(ValidationError):
            cross_unit_alloc.full_clean()

        # Failed payment cannot be allocated
        failed_payment = Payment.objects.create(
            unit=self.unit1,
            amount=Decimal("500.00"),
            payment_date=date(2026, 12, 7),
            method=Payment.Method.CHEQUE,
            status=Payment.Status.FAILED,
        )
        failed_alloc = PaymentAllocation(
            payment=failed_payment,
            maintenance_charge=self.charge1,
            amount=Decimal("500.00"),
        )
        with self.assertRaises(ValidationError):
            failed_alloc.full_clean()

        # Duplicate non-empty transaction_reference blocked by DB constraint
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Payment.objects.create(
                    unit=self.unit1,
                    amount=Decimal("100.00"),
                    payment_date=date(2026, 12, 8),
                    method=Payment.Method.UPI,
                    transaction_reference="TXN-001",
                )


class PaymentAllocationAPITests(APITestCase):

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

        self.treasurer1 = User.objects.create_user(username="alloc_treas1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.treasurer1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.TREASURER,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="alloc_mem1", password="pwd")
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

        self.charge_jan = MaintenanceCharge.objects.create(
            unit=self.unit1,
            billing_month=date(2026, 1, 1),
            amount=Decimal("3500.00"),
            due_date=date(2026, 1, 10),
        )
        self.charge_feb = MaintenanceCharge.objects.create(
            unit=self.unit1,
            billing_month=date(2026, 2, 1),
            amount=Decimal("3500.00"),
            due_date=date(2026, 2, 10),
        )
        self.charge_other_unit = MaintenanceCharge.objects.create(
            unit=self.unit1_b,
            billing_month=date(2026, 1, 1),
            amount=Decimal("4000.00"),
            due_date=date(2026, 1, 10),
        )
        self.charge_soc2 = MaintenanceCharge.objects.create(
            unit=self.unit2,
            billing_month=date(2026, 1, 1),
            amount=Decimal("2500.00"),
            due_date=date(2026, 1, 10),
        )

        self.lump_payment = Payment.objects.create(
            unit=self.unit1,
            amount=Decimal("5000.00"),
            payment_date=date(2026, 2, 1),
            method=Payment.Method.BANK_TRANSFER,
            transaction_reference="ALLOC-NEFT-001",
            paid_by_owner=self.owner1,
        )
        self.extra_payment = Payment.objects.create(
            unit=self.unit1,
            amount=Decimal("3000.00"),
            payment_date=date(2026, 2, 5),
            method=Payment.Method.UPI,
            transaction_reference="ALLOC-UPI-002",
        )
        self.failed_payment = Payment.objects.create(
            unit=self.unit1,
            amount=Decimal("1000.00"),
            payment_date=date(2026, 2, 6),
            method=Payment.Method.CHEQUE,
            status=Payment.Status.FAILED,
        )
        self.payment_other_unit = Payment.objects.create(
            unit=self.unit1_b,
            amount=Decimal("4000.00"),
            payment_date=date(2026, 2, 1),
            method=Payment.Method.CASH,
        )
        self.payment_soc2 = Payment.objects.create(
            unit=self.unit2,
            amount=Decimal("2500.00"),
            payment_date=date(2026, 2, 1),
            method=Payment.Method.CASH,
        )
        self.alloc_soc2 = PaymentAllocation.objects.create(
            payment=self.payment_soc2,
            maintenance_charge=self.charge_soc2,
            amount=Decimal("2500.00"),
        )
        self.alloc_other_unit = PaymentAllocation.objects.create(
            payment=self.payment_other_unit,
            maintenance_charge=self.charge_other_unit,
            amount=Decimal("4000.00"),
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(
            self.client.get("/api/payment-allocations/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_member_reads_own_unit_allocations_only_and_cannot_mutate(self):
        own_alloc = PaymentAllocation.objects.create(
            payment=self.lump_payment,
            maintenance_charge=self.charge_jan,
            amount=Decimal("3500.00"),
        )
        self.client.force_authenticate(user=self.member1)

        list_res = self.client.get("/api/payment-allocations/")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in list_res.data], [own_alloc.id])

        self.assertEqual(
            self.client.get(f"/api/payment-allocations/{self.alloc_other_unit.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/payment-allocations/",
                {
                    "payment": self.lump_payment.id,
                    "maintenance_charge": self.charge_feb.id,
                    "amount": "1500.00",
                },
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_treasurer_split_allocation_updates_balances_and_deletes(self):
        self.client.force_authenticate(user=self.treasurer1)

        # Allocate 3500 to Jan and 1500 to Feb from 5000 lump payment
        res1 = self.client.post(
            "/api/payment-allocations/",
            {
                "payment": self.lump_payment.id,
                "maintenance_charge": self.charge_jan.id,
                "amount": "3500.00",
            },
        )
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)

        res2 = self.client.post(
            "/api/payment-allocations/",
            {
                "payment": self.lump_payment.id,
                "maintenance_charge": self.charge_feb.id,
                "amount": "1500.00",
            },
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        alloc2_id = res2.data["id"]

        # Verify /api/payments/ & /api/maintenance-charges/ computed fields reflect ledger
        pay_res = self.client.get(f"/api/payments/{self.lump_payment.id}/")
        self.assertEqual(pay_res.data["allocated_amount"], "5000.00")
        self.assertEqual(pay_res.data["unallocated_amount"], "0.00")

        feb_res = self.client.get(f"/api/maintenance-charges/{self.charge_feb.id}/")
        self.assertEqual(feb_res.data["allocated_amount"], "1500.00")
        self.assertEqual(feb_res.data["balance_due"], "2000.00")

        # Update & filter & delete
        patch_res = self.client.patch(f"/api/payment-allocations/{alloc2_id}/", {"amount": "1000.00"})
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)

        filt_res = self.client.get(f"/api/payment-allocations/?payment={self.lump_payment.id}")
        self.assertEqual(len(filt_res.data), 2)

        self.assertEqual(
            self.client.delete(f"/api/payment-allocations/{alloc2_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_invalid_allocations_and_cross_society_blocked(self):
        self.client.force_authenticate(user=self.treasurer1)

        PaymentAllocation.objects.create(
            payment=self.lump_payment,
            maintenance_charge=self.charge_jan,
            amount=Decimal("3500.00"),
        )

        # Duplicate (payment, charge) rejected
        dup_res = self.client.post(
            "/api/payment-allocations/",
            {
                "payment": self.lump_payment.id,
                "maintenance_charge": self.charge_jan.id,
                "amount": "500.00",
            },
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Exceeding payment.amount (remaining 1500) rejected
        over_pay = self.client.post(
            "/api/payment-allocations/",
            {
                "payment": self.lump_payment.id,
                "maintenance_charge": self.charge_feb.id,
                "amount": "2000.00",
            },
        )
        self.assertEqual(over_pay.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("amount", over_pay.data)

        # Exceeding maintenance_charge.amount across multiple payments rejected
        over_chg = self.client.post(
            "/api/payment-allocations/",
            {
                "payment": self.extra_payment.id,
                "maintenance_charge": self.charge_jan.id,
                "amount": "100.00",
            },
        )
        self.assertEqual(over_chg.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("amount", over_chg.data)

        # Cross-unit rejected
        cross_unit = self.client.post(
            "/api/payment-allocations/",
            {
                "payment": self.lump_payment.id,
                "maintenance_charge": self.charge_other_unit.id,
                "amount": "500.00",
            },
        )
        self.assertEqual(cross_unit.status_code, status.HTTP_400_BAD_REQUEST)

        # Failed payment rejected
        failed_res = self.client.post(
            "/api/payment-allocations/",
            {
                "payment": self.failed_payment.id,
                "maintenance_charge": self.charge_feb.id,
                "amount": "500.00",
            },
        )
        self.assertEqual(failed_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Cross-society create blocked (400) & retrieve blocked (404)
        cross_soc = self.client.post(
            "/api/payment-allocations/",
            {
                "payment": self.payment_soc2.id,
                "maintenance_charge": self.charge_soc2.id,
                "amount": "100.00",
            },
        )
        self.assertEqual(cross_soc.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.client.get(f"/api/payment-allocations/{self.alloc_soc2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

