from django.db import models

from accounts.models import User
from buildings.models import Building
from societies.models import Society


class Staff(models.Model):

    class EmploymentStatus(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"

    id = models.AutoField(primary_key=True)

    society = models.ForeignKey(
        Society,
        on_delete=models.PROTECT,
        related_name="staff",
    )

    building = models.ForeignKey(
        Building,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="staff",
    )

    full_name = models.CharField(max_length=150)

    designation = models.CharField(max_length=100)

    category = models.CharField(max_length=100)

    phone = models.CharField(max_length=20)

    email = models.EmailField(
        max_length=255,
        blank=True,
    )

    joining_date = models.DateField()

    leaving_date = models.DateField(
        null=True,
        blank=True,
    )

    employment_status = models.CharField(
        max_length=20,
        choices=EmploymentStatus.choices,
    )

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_profile",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(leaving_date__isnull=True)
                    | models.Q(leaving_date__gte=models.F("joining_date"))
                ),
                name="chk_staff_leaving_after_joining",
            ),
        ]

    def __str__(self):
        return self.full_name