from django.db import models

from assets.models import Asset
from staff.models import Staff


class AssetMaintenance(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.AutoField(primary_key=True)

    asset = models.ForeignKey(
        Asset,
        on_delete=models.PROTECT,
        related_name="maintenance_records",
    )

    maintenance_type = models.CharField(max_length=100)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
    )

    service_date = models.DateField()

    description = models.TextField(blank=True)

    performed_by_staff = models.ForeignKey(
        Staff,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="performed_maintenance",
    )

    vendor_name = models.CharField(
        max_length=150,
        blank=True,
    )

    cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    next_due_date = models.DateField(
        null=True,
        blank=True,
    )

    invoice_reference = models.CharField(
        max_length=100,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(cost__isnull=True)
                    | models.Q(cost__gte=0)
                ),
                name="chk_asset_maintenance_cost_non_negative",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(next_due_date__isnull=True)
                    | models.Q(next_due_date__gte=models.F("service_date"))
                ),
                name="chk_asset_maintenance_next_due",
            ),
        ]

    def __str__(self):
        return f"{self.asset.name} - {self.service_date}"