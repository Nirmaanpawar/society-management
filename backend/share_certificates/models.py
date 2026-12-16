from django.db import models
from django.core.exceptions import ValidationError

from ownership.models import Ownership
from societies.models import Society


def validate_pdf(file):
    max_size = 50 * 1024  # 50 KB

    if file.size > max_size:
        raise ValidationError(
            "Share certificate PDF must not exceed 50 KB."
        )

    if not file.name.lower().endswith(".pdf"):
        raise ValidationError(
            "Only PDF files are allowed."
        )

    file.seek(0)
    file_header = file.read(4)
    file.seek(0)

    if file_header != b"%PDF":
        raise ValidationError(
            "The uploaded file is not a valid PDF."
        )


class ShareCertificate(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.AutoField(primary_key=True)

    ownership = models.ForeignKey(
        Ownership,
        on_delete=models.PROTECT,
        related_name="share_certificates",
    )

    society = models.ForeignKey(
        Society,
        on_delete=models.PROTECT,
        related_name="share_certificates",
    )

    certificate_number = models.CharField(max_length=100)

    issue_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
    )

    certificate_file = models.FileField(
    upload_to="share_certificates/",
    validators=[validate_pdf],
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("society", "certificate_number"),
                name="uq_society_certificate_number",
            ),
        ]

    def __str__(self):
        return self.certificate_number