from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    is_platform_admin = models.BooleanField(default=False)

    phone = models.CharField(
        max_length=15,
        blank=True
    )

    def __str__(self):
        return self.username
