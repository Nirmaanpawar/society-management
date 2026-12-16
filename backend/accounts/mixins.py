from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import ValidationError


class ProtectedDeleteMixin:
    """Convert database ProtectedError into a clean 400 Bad Request response."""

    protected_error_message = "Cannot delete this record because dependent records exist."

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({"detail": self.protected_error_message})
