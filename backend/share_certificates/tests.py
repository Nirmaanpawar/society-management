from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from buildings.models import Building, Unit
from owners.models import Owner
from ownership.models import Ownership
from share_certificates.models import ShareCertificate
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class ShareCertificateAuthorizationTests(APITestCase):

    def setUp(self):
        self.today = timezone.localdate()

        # Societies
        self.society1 = Society.objects.create(
            name="Green Valley Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="1 Green Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            contact_phone="1234567890",
        )
        self.society2 = Society.objects.create(
            name="Lake View Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="2 Lake Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411002",
            contact_phone="1234567890",
        )

        # Buildings & Units
        self.building1 = Building.objects.create(
            name="Tower A", address="1 Green Road", city="Pune", pincode="411001", society=self.society1
        )
        self.unit1 = Unit.objects.create(
            building=self.building1, floor=1, unit_number="101", status=Unit.Status.ACTIVE
        )

        self.building2 = Building.objects.create(
            name="Tower B", address="2 Lake Road", city="Pune", pincode="411002", society=self.society2
        )
        self.unit2 = Unit.objects.create(
            building=self.building2, floor=2, unit_number="201", status=Unit.Status.ACTIVE
        )

        # Owners & Ownership
        self.owner1 = Owner.objects.create(full_name="Owner Alice", phone="1234567890")
        self.ownership1 = Ownership.objects.create(
            unit=self.unit1, owner=self.owner1, is_primary=True, acquisition_type="PURCHASE"
        )

        self.owner2 = Owner.objects.create(full_name="Owner Bob", phone="9876543210")
        self.ownership2 = Ownership.objects.create(
            unit=self.unit2, owner=self.owner2, is_primary=True, acquisition_type="PURCHASE"
        )

        # Users
        self.manager_society1 = User.objects.create_user(username="manager_vikram", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager_society1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )

        self.manager_society2 = User.objects.create_user(username="manager_rohit", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager_society2,
            society=self.society2,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )

        self.member_society1 = User.objects.create_user(username="member_rahul", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member_society1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

        # Dummy valid PDF
        self.valid_pdf = SimpleUploadedFile("cert.pdf", b"%PDF-1.4 test certificate content", content_type="application/pdf")

    def test_manager_can_create_share_certificate_in_own_society(self):
        self.client.force_authenticate(user=self.manager_society1)
        pdf = SimpleUploadedFile("cert1.pdf", b"%PDF-1.4 valid content", content_type="application/pdf")
        payload = {
            "ownership": self.ownership1.id,
            "society": self.society1.id,
            "certificate_number": "SC-001",
            "issue_date": str(self.today),
            "status": "ACTIVE",
            "certificate_file": pdf,
        }
        response = self.client.post("/api/share-certificates/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["certificate_number"], "SC-001")

    def test_manager_cannot_create_share_certificate_for_another_society(self):
        self.client.force_authenticate(user=self.manager_society1)
        pdf = SimpleUploadedFile("cert2.pdf", b"%PDF-1.4 valid content", content_type="application/pdf")
        payload = {
            "ownership": self.ownership2.id,
            "society": self.society2.id,
            "certificate_number": "SC-002",
            "issue_date": str(self.today),
            "status": "ACTIVE",
            "certificate_file": pdf,
        }
        response = self.client.post("/api/share-certificates/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("society", response.data)
        self.assertIn("You cannot manage this society.", str(response.data["society"]))

    def test_ownership_society_mismatch_rejected(self):
        self.client.force_authenticate(user=self.manager_society1)
        pdf = SimpleUploadedFile("cert3.pdf", b"%PDF-1.4 valid content", content_type="application/pdf")
        # Ownership 2 belongs to Society 2, but society specified is Society 1
        payload = {
            "ownership": self.ownership2.id,
            "society": self.society1.id,
            "certificate_number": "SC-003",
            "issue_date": str(self.today),
            "status": "ACTIVE",
            "certificate_file": pdf,
        }
        response = self.client.post("/api/share-certificates/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("ownership", response.data)
        self.assertIn("Ownership does not belong to this society.", str(response.data["ownership"]))

    def test_invalid_file_format_rejected(self):
        self.client.force_authenticate(user=self.manager_society1)
        text_file = SimpleUploadedFile("cert.txt", b"not a pdf", content_type="text/plain")
        payload = {
            "ownership": self.ownership1.id,
            "society": self.society1.id,
            "certificate_number": "SC-004",
            "issue_date": str(self.today),
            "status": "ACTIVE",
            "certificate_file": text_file,
        }
        response = self.client.post("/api/share-certificates/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("certificate_file", response.data)

    def test_corrupted_pdf_header_rejected(self):
        self.client.force_authenticate(user=self.manager_society1)
        fake_pdf = SimpleUploadedFile("fake.pdf", b"CORRUPT HEADER", content_type="application/pdf")
        payload = {
            "ownership": self.ownership1.id,
            "society": self.society1.id,
            "certificate_number": "SC-005",
            "issue_date": str(self.today),
            "status": "ACTIVE",
            "certificate_file": fake_pdf,
        }
        response = self.client.post("/api/share-certificates/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("certificate_file", response.data)

    def test_file_size_exceeding_limit_rejected(self):
        self.client.force_authenticate(user=self.manager_society1)
        huge_pdf = SimpleUploadedFile("huge.pdf", b"%PDF" + b"0" * (51 * 1024), content_type="application/pdf")
        payload = {
            "ownership": self.ownership1.id,
            "society": self.society1.id,
            "certificate_number": "SC-006",
            "issue_date": str(self.today),
            "status": "ACTIVE",
            "certificate_file": huge_pdf,
        }
        response = self.client.post("/api/share-certificates/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("certificate_file", response.data)

    def test_manager_can_cancel_certificate(self):
        cert = ShareCertificate.objects.create(
            ownership=self.ownership1,
            society=self.society1,
            certificate_number="SC-CANCEL-001",
            issue_date=self.today,
            status=ShareCertificate.Status.ACTIVE,
            certificate_file=self.valid_pdf,
        )

        self.client.force_authenticate(user=self.manager_society1)
        response = self.client.patch(f"/api/share-certificates/{cert.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cert.refresh_from_db()
        self.assertEqual(cert.status, ShareCertificate.Status.CANCELLED)

    def test_manager_cannot_cancel_certificate_from_other_society(self):
        cert = ShareCertificate.objects.create(
            ownership=self.ownership2,
            society=self.society2,
            certificate_number="SC-CANCEL-002",
            issue_date=self.today,
            status=ShareCertificate.Status.ACTIVE,
            certificate_file=self.valid_pdf,
        )

        # Manager of Society 1 tries to cancel Society 2's certificate
        self.client.force_authenticate(user=self.manager_society1)
        response = self.client.patch(f"/api/share-certificates/{cert.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_manager_can_download_certificate(self):
        cert = ShareCertificate.objects.create(
            ownership=self.ownership1,
            society=self.society1,
            certificate_number="SC-DL-001",
            issue_date=self.today,
            status=ShareCertificate.Status.ACTIVE,
            certificate_file=self.valid_pdf,
        )

        self.client.force_authenticate(user=self.manager_society1)
        response = self.client.get(f"/api/share-certificates/{cert.id}/download/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn("attachment", response["Content-Disposition"])
