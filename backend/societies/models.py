from django.db import models
from django.db.models import Q


class Society(models.Model):

    class RegistrationStatus(models.TextChoices):
        NOT_FORMED = "NOT_FORMED", "Not formed"
        REGISTERED = "REGISTERED", "Registered"

    id = models.AutoField(primary_key=True)

    name = models.CharField(max_length=150)

    registration_status = models.CharField(
        max_length=20,
        choices=RegistrationStatus.choices,
    )

    registration_number = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )

    registration_date = models.DateField(
        null=True,
        blank=True,
    )

    address_line1 = models.CharField(max_length=200)
    address_line2 = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)

    contact_phone = models.CharField(max_length=20)
    contact_email = models.EmailField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        registration_status="NOT_FORMED",
                        registration_number__isnull=True,
                        registration_date__isnull=True,
                    )
                    | Q(
                        registration_status="REGISTERED",
                        registration_number__isnull=False,
                        registration_date__isnull=False,
                    )
                ),
                name="chk_society_registration",
            ),
        ]

    def __str__(self):
        return self.name