from django.db import models
from django.db.models import Q

from accounts.models import User
from societies.models import Society


class Building(models.Model):
    name = models.CharField(max_length=100)
    address = models.TextField()
    city = models.CharField(max_length=50)
    pincode = models.CharField(max_length=10)

    manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="managed_buildings",
    )

    society = models.ForeignKey(
        Society,
        on_delete=models.PROTECT,
        related_name="buildings",
    )

    floor_count = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("society", "name"),
                name="uq_building_society_name",
            ),
            models.CheckConstraint(
                condition=Q(floor_count__isnull=True) | Q(floor_count__gt=0),
                name="chk_building_floor_count",
            ),
        ]

    def __str__(self):
        return self.name


class Unit(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"

    id = models.AutoField(primary_key=True)

    building = models.ForeignKey(
        Building,
        on_delete=models.PROTECT,
        related_name="units",
    )

    floor = models.IntegerField()

    unit_number = models.CharField(max_length=30)

    configuration = models.CharField(max_length=50, blank=True, default="")

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
    )

    area_sqft = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("building", "unit_number"),
                name="uq_unit_building_number",
            ),
            models.CheckConstraint(
                condition=Q(floor__gt=0),
                name="chk_unit_floor_positive",
            ),
            models.CheckConstraint(
                condition=Q(area_sqft__isnull=True) | Q(area_sqft__gt=0),
                name="chk_unit_area_positive",
            ),
        ]

    def __str__(self):
        return f"{self.building.name} — {self.unit_number}"