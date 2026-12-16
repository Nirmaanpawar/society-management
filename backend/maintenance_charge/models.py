from django.db import models

from buildings.models import Unit


class MaintenanceCharge(models.Model):
    id = models.AutoField(primary_key=True)

    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="maintenance_charges",
    )

    billing_month = models.DateField()

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    due_date = models.DateField()

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("unit", "billing_month"),
                name="uq_unit_billing_month",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gte=0),
                name="chk_maintenance_amount_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(billing_month__day=1),
                name="chk_billing_month_first_day",
            ),
        ]

    def __str__(self):
        return f"{self.unit} - {self.billing_month}"