from django.db import models
from django.db.models import Q, Sum
from django.core.exceptions import ValidationError

from payments.models import Payment
from maintenance_charge.models import MaintenanceCharge


class PaymentAllocation(models.Model):
    id = models.AutoField(primary_key=True)

    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="allocations",
    )

    maintenance_charge = models.ForeignKey(
        MaintenanceCharge,
        on_delete=models.PROTECT,
        related_name="payment_allocations",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("payment", "maintenance_charge"),
                name="uq_payment_charge_allocation",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="chk_allocation_amount_positive",
            ),
        ]

    def clean(self):
        super().clean()

        if not self.payment_id or not self.maintenance_charge_id:
            return

        if self.amount is None or self.amount <= 0:
            raise ValidationError({
                "amount": "Allocation amount must be greater than zero."
            })

        if self.payment.unit_id != self.maintenance_charge.unit_id:
            raise ValidationError({
                "maintenance_charge": "Payment and maintenance charge must belong to the same unit."
            })

        if self.payment.status in (Payment.Status.FAILED, Payment.Status.CANCELLED):
            raise ValidationError({
                "payment": "Cannot allocate funds from a failed or cancelled payment."
            })

        if self.amount > self.maintenance_charge.amount:
            raise ValidationError({
                "amount": "Allocation cannot exceed the maintenance charge amount."
            })

        existing_payment_total = (
            PaymentAllocation.objects
            .filter(payment_id=self.payment_id)
            .exclude(pk=self.pk)
            .aggregate(total=Sum("amount"))["total"]
            or 0
        )

        if existing_payment_total + self.amount > self.payment.amount:
            raise ValidationError({
                "amount": "Total allocations cannot exceed the payment amount."
            })

        existing_charge_total = (
            PaymentAllocation.objects
            .filter(maintenance_charge_id=self.maintenance_charge_id)
            .exclude(pk=self.pk)
            .aggregate(total=Sum("amount"))["total"]
            or 0
        )

        if existing_charge_total + self.amount > self.maintenance_charge.amount:
            raise ValidationError({
                "amount": "Total allocations cannot exceed the maintenance charge amount."
            })

    def __str__(self):
        return (
            f"{self.payment_id} → "
            f"{self.maintenance_charge_id}: ₹{self.amount}"
        )