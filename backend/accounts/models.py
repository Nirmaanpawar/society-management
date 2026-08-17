from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    ADMIN = 'ADMIN'
    FACILITY_MANAGER = 'FACILITY_MANAGER'
    TECHNICIAN = 'TECHNICIAN'

    ROLE_CHOICES = [
        (ADMIN, 'Admin'),
        (FACILITY_MANAGER, 'Facility Manager'),
        (TECHNICIAN, 'Technician'),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=TECHNICIAN
    )

    phone = models.CharField(
        max_length=15,
        blank=True
    )

    def __str__(self):
        return self.username

    