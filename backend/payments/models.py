from django.db import models

from buildings.models import Unit
from owners.models import Owner


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        CHEQUE = "CHEQUE", "Cheque"
        UPI = "UPI", "UPI"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.AutoField(primary_key=True)

    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    payment_date = models.DateField()

    method = models.CharField(
        max_length=20,
        choices=Method.choices,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.COMPLETED,
    )

    transaction_reference = models.CharField(
        max_length=100,
        null=True,
        blank=True,
    )

    paid_by_owner = models.ForeignKey(
        Owner,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments_made",
    )

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="chk_payment_amount_positive",
            ),
            models.UniqueConstraint(
                fields=("transaction_reference",),
                condition=(
                    models.Q(transaction_reference__isnull=False)
                    & ~models.Q(transaction_reference="")
                ),
                name="uq_payment_transaction_reference",
            ),
        ]

    def __str__(self):
        return f"{self.unit} - ₹{self.amount}"