import tempfile
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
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


class OwnershipModelConstraintTests(TestCase):

    def setUp(self):
        self.society = Society.objects.create(
            name="Green Valley Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="1 Green Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            contact_phone="9820000001",
        )
        self.building = Building.objects.create(
            name="Tower A",
            address="1 Green Road",
            city="Pune",
            pincode="411001",
            society=self.society,
        )
        self.unit = Unit.objects.create(
            building=self.building,
            floor=1,
            unit_number="101",
            status=Unit.Status.ACTIVE,
        )
        self.owner_priya = Owner.objects.create(full_name="Priya Sharma", phone="9810000001")
        self.owner_rahul = Owner.objects.create(full_name="Rahul Verma", phone="9810000002")

    def test_m2m_traversal_and_co_ownership_percentages(self):
        o1 = Ownership.objects.create(
            unit=self.unit,
            owner=self.owner_priya,
            is_primary=True,
            ownership_percentage=Decimal("60.00"),
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )
        o2 = Ownership(
            unit=self.unit,
            owner=self.owner_rahul,
            is_primary=False,
            ownership_percentage=Decimal("40.00"),
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )
        o2.full_clean()
        o2.save()

        self.assertIn(self.unit, self.owner_priya.units.all())
        self.assertEqual(self.unit.owners.count(), 2)

        # Updating o2 to exceed 100% combined must fail clean()
        o2.ownership_percentage = Decimal("50.00")
        with self.assertRaises(ValidationError):
            o2.full_clean()

        # Value > 100 fails DB CheckConstraint
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Ownership.objects.filter(pk=o1.pk).update(ownership_percentage=Decimal("105.00"))

    def test_historical_primary_owner_transfer_preserved(self):
        # Historical primary owner who ended tenure in 2024
        Ownership.objects.create(
            unit=self.unit,
            owner=self.owner_priya,
            is_primary=True,
            start_date=date(2020, 1, 1),
            start_date_precision=Ownership.DatePrecision.DATE,
            end_date=date(2024, 12, 31),
            end_date_precision=Ownership.DatePrecision.DATE,
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )
        # New active primary owner allowed because previous primary ownership has end_date set
        new_primary = Ownership.objects.create(
            unit=self.unit,
            owner=self.owner_rahul,
            is_primary=True,
            start_date=date(2025, 1, 1),
            start_date_precision=Ownership.DatePrecision.DATE,
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )
        self.assertIsNotNone(new_primary.pk)

        # Second simultaneous active primary owner blocked by uq_primary_owner_per_unit
        third_owner = Owner.objects.create(full_name="Anita Rao", phone="9810000003")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Ownership.objects.create(
                    unit=self.unit,
                    owner=third_owner,
                    is_primary=True,
                    acquisition_type=Ownership.AcquisitionType.PURCHASE,
                )


class OwnershipAPITests(APITestCase):

    def setUp(self):
        self.today = timezone.localdate()
        self.society1 = Society.objects.create(
            name="Green Valley Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="1 Green Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            contact_phone="9820000001",
        )
        self.society2 = Society.objects.create(
            name="Lake View Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="2 Lake Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411002",
            contact_phone="9820000002",
        )
        self.bldg1 = Building.objects.create(
            name="Tower A", address="1 Green Road", city="Pune", pincode="411001", society=self.society1
        )
        self.bldg2 = Building.objects.create(
            name="Lake Tower", address="2 Lake Road", city="Pune", pincode="411002", society=self.society2
        )
        self.unit1 = Unit.objects.create(building=self.bldg1, floor=1, unit_number="101", status=Unit.Status.ACTIVE)
        self.unit1_b = Unit.objects.create(building=self.bldg1, floor=1, unit_number="102", status=Unit.Status.ACTIVE)
        self.unit2 = Unit.objects.create(building=self.bldg2, floor=2, unit_number="201", status=Unit.Status.ACTIVE)

        self.manager1 = User.objects.create_user(username="own_mgr1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.manager1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today,
        )
        self.member1 = User.objects.create_user(username="own_mem1", password="pwd")
        UserSocietyRole.objects.create(
            user=self.member1,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
        )

        self.owner1 = Owner.objects.create(full_name="Priya Sharma", phone="9810000001", user=self.member1)
        self.owner_co = Owner.objects.create(full_name="Kiran Sharma", phone="9810000009")
        self.owner2 = Owner.objects.create(full_name="Rohit Verma", phone="9810000002")

        self.ownership1 = Ownership.objects.create(
            unit=self.unit1,
            owner=self.owner1,
            is_primary=True,
            ownership_percentage=Decimal("60.00"),
            start_date=date(2023, 1, 1),
            start_date_precision=Ownership.DatePrecision.DATE,
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )
        self.ownership_other_unit = Ownership.objects.create(
            unit=self.unit1_b,
            owner=self.owner_co,
            is_primary=True,
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )
        self.ownership_soc2 = Ownership.objects.create(
            unit=self.unit2,
            owner=self.owner2,
            is_primary=True,
            acquisition_type=Ownership.AcquisitionType.PURCHASE,
        )

    def test_unauthenticated_returns_401(self):
        self.assertEqual(self.client.get("/api/ownerships/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_member_reads_only_own_ownership_and_cannot_mutate(self):
        self.client.force_authenticate(user=self.member1)

        res = self.client.get("/api/ownerships/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in res.data], [self.ownership1.id])

        self.assertEqual(
            self.client.get(f"/api/ownerships/{self.ownership_other_unit.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/ownerships/",
                {
                    "unit": self.unit1.id,
                    "owner": self.owner_co.id,
                    "is_primary": False,
                    "acquisition_type": Ownership.AcquisitionType.PURCHASE,
                },
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_manager_co_ownership_percentage_and_cross_society_isolation(self):
        self.client.force_authenticate(user=self.manager1)

        # Create 40% co-owner
        co_res = self.client.post(
            "/api/ownerships/",
            {
                "unit": self.unit1.id,
                "owner": self.owner_co.id,
                "is_primary": False,
                "ownership_percentage": "40.00",
                "acquisition_type": Ownership.AcquisitionType.PURCHASE,
            },
        )
        self.assertEqual(co_res.status_code, status.HTTP_201_CREATED)
        co_id = co_res.data["id"]

        # Exceeding 100% total rejected
        over_res = self.client.post(
            "/api/ownerships/",
            {
                "unit": self.unit1.id,
                "owner": self.owner2.id,
                "is_primary": False,
                "ownership_percentage": "10.00",
                "acquisition_type": Ownership.AcquisitionType.GIFT,
            },
        )
        self.assertEqual(over_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("ownership_percentage", over_res.data)

        # Second active primary owner rejected
        dup_primary = self.client.post(
            "/api/ownerships/",
            {
                "unit": self.unit1.id,
                "owner": self.owner2.id,
                "is_primary": True,
                "acquisition_type": Ownership.AcquisitionType.PURCHASE,
            },
        )
        self.assertEqual(dup_primary.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("is_primary", dup_primary.data)

        # Cross-society unit ownership creation rejected
        cross_res = self.client.post(
            "/api/ownerships/",
            {
                "unit": self.unit2.id,
                "owner": self.owner1.id,
                "is_primary": False,
                "acquisition_type": Ownership.AcquisitionType.PURCHASE,
            },
        )
        self.assertEqual(cross_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Filtering & delete co-owner
        filter_res = self.client.get(f"/api/ownerships/?unit={self.unit1.id}&active=true")
        self.assertEqual(filter_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(filter_res.data), 2)

        del_res = self.client.delete(f"/api/ownerships/{co_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

    def test_historical_transfer_and_protected_share_certificate_delete(self):
        self.client.force_authenticate(user=self.manager1)

        # End Priya's primary ownership with historical record preserved
        end_res = self.client.patch(
            f"/api/ownerships/{self.ownership1.id}/",
            {
                "end_date": str(self.today - timedelta(days=1)),
                "end_date_precision": Ownership.DatePrecision.DATE,
            },
        )
        self.assertEqual(end_res.status_code, status.HTTP_200_OK)

        # Assign new primary owner cleanly
        new_res = self.client.post(
            "/api/ownerships/",
            {
                "unit": self.unit1.id,
                "owner": self.owner_co.id,
                "is_primary": True,
                "ownership_percentage": "100.00",
                "start_date": str(self.today),
                "start_date_precision": Ownership.DatePrecision.DATE,
                "acquisition_type": Ownership.AcquisitionType.PURCHASE,
            },
        )
        self.assertEqual(new_res.status_code, status.HTTP_201_CREATED)

        # Deleting ownership linked to a share certificate returns 400 (PROTECT)
        pdf = SimpleUploadedFile("sc.pdf", b"%PDF-1.4\n%%EOF\n", content_type="application/pdf")
        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                ShareCertificate.objects.create(
                    ownership=self.ownership1,
                    society=self.society1,
                    certificate_number="SC-HIST-001",
                    issue_date=date(2023, 2, 1),
                    status=ShareCertificate.Status.ACTIVE,
                    certificate_file=pdf,
                )
                del_protected = self.client.delete(f"/api/ownerships/{self.ownership1.id}/")
                self.assertEqual(del_protected.status_code, status.HTTP_400_BAD_REQUEST)

