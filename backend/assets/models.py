from django.db import models
from buildings.models import Building
from accounts.models import User


class AssetCategory(models.Model):

    id = models.AutoField(primary_key=True)

    name = models.CharField(
        max_length=100,
        unique=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Asset(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        UNDER_MAINTENANCE = "UNDER_MAINTENANCE", "Under maintenance"
        OUT_OF_SERVICE = "OUT_OF_SERVICE", "Out of service"
        RETIRED = "RETIRED", "Retired"

    name = models.CharField(max_length=100)

    category = models.ForeignKey(
        AssetCategory,
        on_delete=models.PROTECT,
        related_name="assets"
    )

    serial_number = models.CharField(
        max_length=100,
        unique=True
    )

    status = models.CharField(
        max_length=50,
        choices=Status.choices,
    )

    building = models.ForeignKey(
        Building,
        on_delete=models.CASCADE
    )

    assigned_to = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_assets"
    )
    responsible_staff = models.ForeignKey(
    "staff.Staff",
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="responsible_assets",
    )

    def __str__(self):
        return self.name
