from django.db import models

from accounts.models import User
from societies.models import Society


class AuditLog(models.Model):

    id = models.AutoField(primary_key=True)

    occurred_at = models.DateTimeField(
        auto_now_add=True
    )

    actor_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )

    society = models.ForeignKey(
        Society,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )

    action = models.CharField(
        max_length=100
    )

    entity_type = models.CharField(
        max_length=100
    )

    entity_id = models.IntegerField(
        null=True,
        blank=True
    )

    summary = models.TextField(
        blank=True
    )

    changes = models.JSONField(
        null=True,
        blank=True
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.action} - {self.entity_type}"