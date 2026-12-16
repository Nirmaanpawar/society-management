from django.db import models

from accounts.models import User


class Owner(models.Model):

    id = models.AutoField(primary_key=True)

    full_name = models.CharField(max_length=150)

    phone = models.CharField(max_length=20)

    email = models.EmailField(
        max_length=255,
        blank=True
    )

    correspondence_address = models.TextField(
        blank=True
    )

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owner_profile"
    )

    units = models.ManyToManyField(
        "buildings.Unit",
        through="ownership.Ownership",
        related_name="owners",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name