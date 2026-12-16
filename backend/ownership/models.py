from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, Sum

from buildings.models import Unit
from owners.models import Owner


class Ownership(models.Model):

    class DatePrecision(models.TextChoices):
        YEAR = "YEAR", "Year"
        MONTH = "MONTH", "Month & Year"
        DATE = "DATE", "Full Date"

    class AcquisitionType(models.TextChoices):
        PURCHASE = "PURCHASE", "Purchase"
        INHERITANCE = "INHERITANCE", "Inheritance"
        GIFT = "GIFT", "Gift"
        OTHER = "OTHER", "Other"

    id = models.AutoField(primary_key=True)

    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="ownerships",
    )

    owner = models.ForeignKey(
        Owner,
        on_delete=models.PROTECT,
        related_name="ownerships",
    )

    is_primary = models.BooleanField()

    ownership_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    # Can be NULL when historical ownership date is genuinely unknown.
    start_date = models.DateField(
        null=True,
        blank=True,
    )

    start_date_precision = models.CharField(
        max_length=10,
        choices=DatePrecision.choices,
        null=True,
        blank=True,
    )

    end_date = models.DateField(
        null=True,
        blank=True,
    )

    end_date_precision = models.CharField(
        max_length=10,
        choices=DatePrecision.choices,
        null=True,
        blank=True,
    )

    acquisition_type = models.CharField(
        max_length=20,
        choices=AcquisitionType.choices,
    )

    reference_no = models.CharField(
        max_length=100,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
        models.UniqueConstraint(
            fields=("unit",),
            condition=Q(is_primary=True, end_date__isnull=True),
            name="uq_primary_owner_per_unit",
        ),
        models.CheckConstraint(
            condition=(
                Q(ownership_percentage__isnull=True)
                | (Q(ownership_percentage__gt=0) & Q(ownership_percentage__lte=100))
            ),
            name="chk_ownership_percentage_range",
        ),

        models.CheckConstraint(
            condition=(
                Q(start_date__isnull=True, start_date_precision__isnull=True)
                |
                Q(start_date__isnull=False, start_date_precision__isnull=False)
            ),
            name="chk_ownership_start_precision",
        ),

        models.CheckConstraint(
            condition=(
                Q(end_date__isnull=True, end_date_precision__isnull=True)
                |
                Q(end_date__isnull=False, end_date_precision__isnull=False)
            ),
            name="chk_ownership_end_precision",
        ),

        models.CheckConstraint(
            condition=(
                Q(end_date__isnull=True)
                |
                Q(start_date__isnull=True)
                |
                Q(end_date__gte=models.F("start_date"))
            ),
            name="chk_ownership_date_order",
        ),
    ]


    def clean(self):
        super().clean()

        if (self.start_date is None) != (self.start_date_precision is None):
            raise ValidationError("start_date and start_date_precision must either both be set or both be null.")
        if (self.end_date is None) != (self.end_date_precision is None):
            raise ValidationError("end_date and end_date_precision must either both be set or both be null.")
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "end_date cannot be earlier than start_date."})

        if self.ownership_percentage is not None:
            if self.ownership_percentage <= 0 or self.ownership_percentage > Decimal("100.00"):
                raise ValidationError({"ownership_percentage": "Ownership percentage must be between 0.01 and 100.00."})
            if self.unit_id and self.end_date is None:
                existing_total = (
                    Ownership.objects.filter(
                        unit_id=self.unit_id,
                        end_date__isnull=True,
                        ownership_percentage__isnull=False,
                    )
                    .exclude(pk=self.pk)
                    .aggregate(total=Sum("ownership_percentage"))["total"]
                    or Decimal("0.00")
                )
                if existing_total + self.ownership_percentage > Decimal("100.00"):
                    raise ValidationError(
                        {"ownership_percentage": "Total active ownership percentage for a unit cannot exceed 100%."}
                    )

    def __str__(self):
        return f"{self.owner.full_name} - {self.unit}"