from django.db import models
from buildings.models import Building


class Asset(models.Model):

    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    UNDER_MAINTENANCE = "UNDER_MAINTENANCE"

    STATUS_CHOICES = [
        (ACTIVE, "Active"),
        (INACTIVE, "Inactive"),
        (UNDER_MAINTENANCE, "Under Maintenance"),
    ]

    name = models.CharField(
        max_length=100
    )

    category = models.CharField(
        max_length=100
    )

    serial_number = models.CharField(
        max_length=100,
        unique=True
    )

    purchase_date = models.DateField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default=ACTIVE
    )

    building = models.ForeignKey(
        Building,
        on_delete=models.CASCADE,
        related_name="assets"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )


    def __str__(self):
        return self.name