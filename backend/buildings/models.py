from django.db import models
from accounts.models import User


class Building(models.Model):

    name = models.CharField(max_length=100)

    address = models.TextField()

    city = models.CharField(max_length=50)

    pincode = models.CharField(max_length=10)

    manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="managed_buildings"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.name