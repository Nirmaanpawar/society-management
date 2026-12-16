from django.db import models

from accounts.models import User
from societies.models import Society


class UserSocietyRole(models.Model):

    class RoleChoices(models.TextChoices):
        CHAIRMAN = "CHAIRMAN", "Chairman"
        SECRETARY = "SECRETARY", "Secretary"
        TREASURER = "TREASURER", "Treasurer"
        FACILITY_MANAGER = "FACILITY_MANAGER", "Facility Manager"
        TECHNICIAN = "TECHNICIAN", "Technician"
        WATCHMAN = "WATCHMAN", "Watchman"
        MEMBER = "MEMBER", "Member"

    # Convenient groupings for permission checking
    LEADERSHIP_ROLES = (RoleChoices.CHAIRMAN, RoleChoices.SECRETARY)
    FINANCIAL_ROLES = (RoleChoices.TREASURER, RoleChoices.SECRETARY, RoleChoices.CHAIRMAN)
    FACILITY_MANAGEMENT_ROLES = (RoleChoices.FACILITY_MANAGER,)
    TECHNICIAN_ROLES = (RoleChoices.TECHNICIAN,)
    ALL_ROLES = RoleChoices.values

    id = models.AutoField(primary_key=True)

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="society_roles",
    )

    society = models.ForeignKey(
        Society,
        on_delete=models.PROTECT,
        related_name="user_roles",
    )

    role = models.CharField(
        max_length=50,
        choices=RoleChoices.choices,
    )

    start_date = models.DateField()

    end_date = models.DateField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(end_date__isnull=True)
                    | models.Q(end_date__gte=models.F("start_date"))
                ),
                name="chk_user_role_dates",
            ),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.society.name} - {self.role}"