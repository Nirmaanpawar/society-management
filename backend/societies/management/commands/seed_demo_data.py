from datetime import date, timedelta
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from assets.models import Asset, AssetCategory
from buildings.models import Building, Unit
from maintenance.models import Maintenance
from maintenance_charge.models import MaintenanceCharge
from meetings.models import Meeting
from owners.models import Owner
from ownership.models import Ownership
from payment_allocation.models import PaymentAllocation
from payments.models import Payment
from resolutions.models import Resolution
from share_certificates.models import ShareCertificate
from societies.models import Society
from user_society_roles.models import UserSocietyRole


DEMO_PDF_BYTES = (
    b"%PDF-1.4\n"
    b"1 0 obj\n<< /Type /Catalog >>\nendobj\n"
    b"trailer\n<< /Root 1 0 R >>\n"
    b"%%EOF\n"
)


class Command(BaseCommand):
    help = "Seed realistic multi-tenant demo data for societies, buildings, assets, maintenance, and billing."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="DemoPass@123",
            help="Password assigned to newly created demo users (default: DemoPass@123).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()
        demo_password = options["password"]

        # 1. Societies
        green_valley, _ = Society.objects.get_or_create(
            name="Green Valley Society",
            defaults={
                "registration_status": Society.RegistrationStatus.REGISTERED,
                "registration_number": "MH/PUN/HSG/2020/101",
                "registration_date": date(2020, 6, 15),
                "address_line1": "1 Green Road",
                "city": "Pune",
                "state": "Maharashtra",
                "postal_code": "411001",
                "contact_phone": "9820000001",
                "contact_email": "office@greenvalley.example.com",
            },
        )
        lake_view, _ = Society.objects.get_or_create(
            name="Lake View Society",
            defaults={
                "registration_status": Society.RegistrationStatus.NOT_FORMED,
                "address_line1": "2 Lake Road",
                "city": "Pune",
                "state": "Maharashtra",
                "postal_code": "411002",
                "contact_phone": "9820000002",
                "contact_email": "office@lakeview.example.com",
            },
        )

        # 2. Users
        admin_user = self._get_or_create_user(
            username="anil_admin",
            email="anil@example.com",
            phone="9810000000",
            password=demo_password,
            is_platform_admin=True,
            is_staff=True,
            is_superuser=True,
        )
        vikram = self._get_or_create_user(
            username="vikram",
            email="vikram@example.com",
            phone="9810000001",
            password=demo_password,
        )
        rahul = self._get_or_create_user(
            username="rahul",
            email="rahul@example.com",
            phone="9810000002",
            password=demo_password,
        )
        priya = self._get_or_create_user(
            username="priya",
            email="priya@example.com",
            phone="9810000003",
            password=demo_password,
        )
        anita = self._get_or_create_user(
            username="anita",
            email="anita@example.com",
            phone="9810000004",
            password=demo_password,
        )

        # 3. Society Role Assignments
        RoleChoices = UserSocietyRole.RoleChoices
        role_specs = [
            (vikram, green_valley, RoleChoices.FACILITY_MANAGER, today - timedelta(days=90)),
            (vikram, lake_view, RoleChoices.MEMBER, today - timedelta(days=60)),
            (rahul, green_valley, RoleChoices.TECHNICIAN, today - timedelta(days=60)),
            (priya, green_valley, RoleChoices.MEMBER, today - timedelta(days=120)),
            (anita, lake_view, RoleChoices.FACILITY_MANAGER, today - timedelta(days=90)),
        ]
        for user, society, role, start_date in role_specs:
            UserSocietyRole.objects.get_or_create(
                user=user,
                society=society,
                role=role,
                defaults={"start_date": start_date},
            )

        # 4. Buildings & Units
        gv_tower_a, _ = Building.objects.get_or_create(
            society=green_valley,
            name="Tower A",
            defaults={
                "address": "1 Green Road",
                "city": "Pune",
                "pincode": "411001",
                "manager": vikram,
                "floor_count": 12,
            },
        )
        gv_tower_b, _ = Building.objects.get_or_create(
            society=green_valley,
            name="Tower B",
            defaults={
                "address": "1 Green Road",
                "city": "Pune",
                "pincode": "411001",
                "manager": vikram,
                "floor_count": 10,
            },
        )
        lv_tower_a, _ = Building.objects.get_or_create(
            society=lake_view,
            name="Tower A",
            defaults={
                "address": "2 Lake Road",
                "city": "Pune",
                "pincode": "411002",
                "manager": anita,
                "floor_count": 6,
            },
        )

        unit_101, _ = Unit.objects.get_or_create(
            building=gv_tower_a,
            unit_number="101",
            defaults={"floor": 1, "status": Unit.Status.ACTIVE, "area_sqft": Decimal("1250.00")},
        )
        Unit.objects.get_or_create(
            building=gv_tower_a,
            unit_number="102",
            defaults={"floor": 1, "status": Unit.Status.ACTIVE, "area_sqft": Decimal("1100.00")},
        )
        Unit.objects.get_or_create(
            building=gv_tower_b,
            unit_number="201",
            defaults={"floor": 2, "status": Unit.Status.ACTIVE, "area_sqft": Decimal("1400.00")},
        )
        unit_301, _ = Unit.objects.get_or_create(
            building=lv_tower_a,
            unit_number="301",
            defaults={"floor": 3, "status": Unit.Status.ACTIVE, "area_sqft": Decimal("950.00")},
        )

        # 5. Owners & Ownerships
        owner_priya, _ = Owner.objects.get_or_create(
            user=priya,
            defaults={
                "full_name": "Priya Sharma",
                "phone": "9810000003",
                "email": "priya@example.com",
            },
        )
        owner_vikram, _ = Owner.objects.get_or_create(
            user=vikram,
            defaults={
                "full_name": "Vikram Patel",
                "phone": "9810000001",
                "email": "vikram@example.com",
            },
        )

        ownership_priya, _ = Ownership.objects.get_or_create(
            unit=unit_101,
            owner=owner_priya,
            defaults={
                "is_primary": True,
                "start_date": date(2023, 4, 1),
                "start_date_precision": Ownership.DatePrecision.DATE,
                "acquisition_type": Ownership.AcquisitionType.PURCHASE,
                "reference_no": "DEED-GV-101",
            },
        )
        Ownership.objects.get_or_create(
            unit=unit_301,
            owner=owner_vikram,
            defaults={
                "is_primary": True,
                "start_date": date(2024, 1, 15),
                "start_date_precision": Ownership.DatePrecision.DATE,
                "acquisition_type": Ownership.AcquisitionType.PURCHASE,
                "reference_no": "DEED-LV-301",
            },
        )

        # 6. Asset Categories & Assets
        cat_elevator, _ = AssetCategory.objects.get_or_create(name="Elevator")
        cat_generator, _ = AssetCategory.objects.get_or_create(name="Generator")
        cat_pump, _ = AssetCategory.objects.get_or_create(name="Water Pump")

        asset_lift, _ = Asset.objects.get_or_create(
            serial_number="GV-ELV-001",
            defaults={
                "name": "Tower A Passenger Lift",
                "category": cat_elevator,
                "status": Asset.Status.ACTIVE,
                "building": gv_tower_a,
                "assigned_to": rahul,
            },
        )
        asset_gen, _ = Asset.objects.get_or_create(
            serial_number="GV-GEN-001",
            defaults={
                "name": "Backup Diesel Generator",
                "category": cat_generator,
                "status": Asset.Status.UNDER_MAINTENANCE,
                "building": gv_tower_a,
                "assigned_to": rahul,
            },
        )
        Asset.objects.get_or_create(
            serial_number="LV-PMP-001",
            defaults={
                "name": "Lake View Borewell Pump",
                "category": cat_pump,
                "status": Asset.Status.ACTIVE,
                "building": lv_tower_a,
            },
        )

        # 7. Maintenance Tickets
        Maintenance.objects.get_or_create(
            asset=asset_gen,
            reported_by=priya,
            issue_description="Backup generator is rattling loudly and leaking oil.",
            defaults={
                "assigned_to": rahul,
                "status": "IN_PROGRESS",
            },
        )
        Maintenance.objects.get_or_create(
            asset=asset_lift,
            reported_by=priya,
            issue_description="Floor 4 call button light is flickering.",
            defaults={
                "status": "OPEN",
            },
        )

        # 8. Share Certificate
        if not ShareCertificate.objects.filter(
            society=green_valley, certificate_number="GV-SC-001"
        ).exists():
            cert = ShareCertificate(
                ownership=ownership_priya,
                society=green_valley,
                certificate_number="GV-SC-001",
                issue_date=date(2023, 5, 1),
                status=ShareCertificate.Status.ACTIVE,
            )
            cert.certificate_file.save("gv_sc_001.pdf", ContentFile(DEMO_PDF_BYTES), save=False)
            cert.save()

        # 9. Financial Charges, Payments & Allocations
        billing_month = date(today.year, today.month, 1)
        charge, _ = MaintenanceCharge.objects.get_or_create(
            unit=unit_101,
            billing_month=billing_month,
            defaults={
                "amount": Decimal("3500.00"),
                "due_date": billing_month + timedelta(days=9),
                "remarks": "Monthly maintenance dues",
            },
        )
        payment, _ = Payment.objects.get_or_create(
            transaction_reference="DEMO-UPI-GV-101-001",
            defaults={
                "unit": unit_101,
                "amount": Decimal("3500.00"),
                "payment_date": today,
                "method": Payment.Method.UPI,
                "paid_by_owner": owner_priya,
                "remarks": "UPI payment for current month maintenance",
            },
        )
        PaymentAllocation.objects.get_or_create(
            payment=payment,
            maintenance_charge=charge,
            defaults={"amount": Decimal("3500.00")},
        )

        # 10. Governance: Meeting & Resolution
        agm, _ = Meeting.objects.get_or_create(
            society=green_valley,
            title="Annual General Meeting",
            defaults={
                "meeting_type": "AGM",
                "scheduled_at": timezone.now() + timedelta(days=14),
                "venue": "Green Valley Clubhouse",
                "status": Meeting.Status.SCHEDULED,
                "notice_date": today,
                "agenda": "Review annual maintenance budget and rooftop solar proposal.",
                "quorum_required": 20,
            },
        )
        Resolution.objects.get_or_create(
            meeting=agm,
            resolution_number="RES-01",
            defaults={
                "title": "Rooftop Solar Panel Installation",
                "description": "Approve vendor quote for 25 kW rooftop solar installation on Tower A.",
                "status": Resolution.Status.PROPOSED,
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data seeded successfully (users: {admin_user.username}, "
                f"{vikram.username}, {rahul.username}, {priya.username}, {anita.username})."
            )
        )

    def _get_or_create_user(
        self,
        username,
        email,
        phone,
        password,
        is_platform_admin=False,
        is_staff=False,
        is_superuser=False,
    ):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "phone": phone,
                "is_platform_admin": is_platform_admin,
                "is_staff": is_staff,
                "is_superuser": is_superuser,
            },
        )
        if created:
            user.set_password(password)
            user.save(update_fields=["password"])
        return user
