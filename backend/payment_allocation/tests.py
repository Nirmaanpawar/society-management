from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from buildings.models import Building, Unit
from maintenance_charge.models import MaintenanceCharge
from payment_allocation.models import PaymentAllocation
from payments.models import Payment
from societies.models import Society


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
