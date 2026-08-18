from django.db import models
from buildings.models import Building
from accounts.models import User


class Asset(models.Model):

    name = models.CharField(max_length=100)

    category = models.CharField(max_length=100)

    serial_number = models.CharField(
        max_length=100,
        unique=True
    )

    status = models.CharField(
        max_length=50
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