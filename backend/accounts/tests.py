from datetime import timedelta

from django.test import RequestFactory, TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from accounts.permissions import IsAdminOrManager, can_manage_society
from societies.models import Society
from user_society_roles.models import UserSocietyRole


class SocietyRolePermissionTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.society = Society.objects.create(
            name="Test Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="1 Test Road",
            address_line2="",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            contact_phone="1234567890",
        )
        self.user = User.objects.create_user(
            username="manager", password="test-password"
        )

    def test_user_without_society_assignment_does_not_get_access(self):
        request = RequestFactory().get("/")
        request.user = self.user

        self.assertFalse(IsAdminOrManager().has_permission(request, None))
        self.assertFalse(can_manage_society(self.user, self.society))

    def test_platform_admin_has_access_without_society_assignment(self):
        self.user.is_platform_admin = True
        self.user.save(update_fields=["is_platform_admin"])

        request = RequestFactory().get("/")
        request.user = self.user

        self.assertTrue(IsAdminOrManager().has_permission(request, None))
        self.assertTrue(can_manage_society(self.user, self.society))

    def test_active_manager_assignment_grants_access_only_to_assigned_society(self):
        other_society = Society.objects.create(
            name="Other Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="2 Test Road",
            address_line2="",
            city="Pune",
            state="Maharashtra",
            postal_code="411002",
            contact_phone="1234567890",
        )
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society,
            role="FACILITY_MANAGER",
            start_date=self.today,
        )

        self.assertTrue(can_manage_society(self.user, self.society))
        self.assertFalse(can_manage_society(self.user, other_society))

    def test_expired_or_future_manager_assignment_does_not_grant_access(self):
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society,
            role="FACILITY_MANAGER",
            start_date=self.today - timedelta(days=10),
            end_date=self.today - timedelta(days=1),
        )

        self.assertFalse(can_manage_society(self.user, self.society))

    def test_future_start_date_does_not_grant_access(self):
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society,
            role="FACILITY_MANAGER",
            start_date=self.today + timedelta(days=1),
        )

        self.assertFalse(can_manage_society(self.user, self.society))

    def test_end_date_today_is_still_active(self):
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society,
            role="FACILITY_MANAGER",
            start_date=self.today - timedelta(days=5),
            end_date=self.today,
        )

        self.assertTrue(can_manage_society(self.user, self.society))

    def test_chairman_and_members_do_not_automatically_get_facility_manager_permissions(self):
        from user_society_roles.models import UserSocietyRole
        RoleChoices = UserSocietyRole.RoleChoices

        for non_facility_role in [RoleChoices.CHAIRMAN, RoleChoices.SECRETARY, RoleChoices.TREASURER, RoleChoices.MEMBER, RoleChoices.WATCHMAN]:
            u = User.objects.create_user(username=f"user_{non_facility_role.lower()}", password="pwd")
            UserSocietyRole.objects.create(
                user=u,
                society=self.society,
                role=non_facility_role,
                start_date=self.today,
            )
            self.assertFalse(
                can_manage_society(u, self.society),
                f"Role {non_facility_role} should not automatically get facility manager permissions"
            )

    def test_object_level_permission_enforces_society_isolation(self):
        from buildings.models import Building
        other_society = Society.objects.create(
            name="Other Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="2 Test Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411002",
            contact_phone="1234567890",
        )
        building_own = Building.objects.create(
            name="Own Tower",
            address="1 Test Road",
            city="Pune",
            pincode="411001",
            society=self.society,
        )
        building_other = Building.objects.create(
            name="Other Tower",
            address="2 Test Road",
            city="Pune",
            pincode="411002",
            society=other_society,
        )

        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society,
            role="FACILITY_MANAGER",
            start_date=self.today,
        )

        request = RequestFactory().get("/")
        request.user = self.user
        permission = IsAdminOrManager()

        # Manager should have object-level access to their own society's building:
        self.assertTrue(permission.has_object_permission(request, None, building_own))

        # Manager should be FORBIDDEN from accessing other society's building:
        self.assertFalse(permission.has_object_permission(request, None, building_other))

        # Platform Admin should have object-level access across all societies:
        self.user.is_platform_admin = True
        self.user.save(update_fields=["is_platform_admin"])
        self.assertTrue(permission.has_object_permission(request, None, building_own))
        self.assertTrue(permission.has_object_permission(request, None, building_other))

    def test_multi_society_role_separation_for_same_user(self):
        from accounts.permissions import has_society_role
        other_society = Society.objects.create(
            name="Second Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="3 Test Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411003",
            contact_phone="1234567890",
        )
        third_society = Society.objects.create(
            name="Third Society",
            registration_status=Society.RegistrationStatus.NOT_FORMED,
            address_line1="4 Test Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411004",
            contact_phone="1234567890",
        )

        # Same user is Chairman in Society 1, Member in Society 2, and has NO role in Society 3:
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society,
            role="CHAIRMAN",
            start_date=self.today,
        )
        UserSocietyRole.objects.create(
            user=self.user,
            society=other_society,
            role="MEMBER",
            start_date=self.today,
        )

        self.assertTrue(has_society_role(self.user, self.society, ["CHAIRMAN"]))
        self.assertFalse(can_manage_society(self.user, self.society))

        self.assertTrue(has_society_role(self.user, other_society, ["MEMBER"]))
        self.assertFalse(can_manage_society(self.user, other_society))

        self.assertFalse(has_society_role(self.user, third_society))
        self.assertFalse(can_manage_society(self.user, third_society))


class CurrentUserEndpointTests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()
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
            contact_phone="0987654321",
        )
        self.user = User.objects.create_user(
            username="vikram",
            email="vikram@example.com",
            phone="9876543210",
            password="test-password",
        )

    def test_unauthenticated_request_returns_401(self):
        response = self.client.get("/api/accounts/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_without_roles_receives_empty_society_roles(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/api/accounts/me/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "vikram")
        self.assertEqual(response.data["email"], "vikram@example.com")
        self.assertEqual(response.data["phone"], "9876543210")
        self.assertFalse(response.data["is_platform_admin"])
        self.assertEqual(response.data["society_roles"], [])

    def test_returns_only_active_society_roles(self):
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.FACILITY_MANAGER,
            start_date=self.today - timedelta(days=5),
        )
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society2,
            role=UserSocietyRole.RoleChoices.MEMBER,
            start_date=self.today,
            end_date=self.today,
        )
        # Expired role should not appear
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society2,
            role=UserSocietyRole.RoleChoices.CHAIRMAN,
            start_date=self.today - timedelta(days=30),
            end_date=self.today - timedelta(days=1),
        )
        # Future role should not appear
        UserSocietyRole.objects.create(
            user=self.user,
            society=self.society1,
            role=UserSocietyRole.RoleChoices.SECRETARY,
            start_date=self.today + timedelta(days=1),
        )

        self.client.force_authenticate(user=self.user)
        response = self.client.get("/api/accounts/me/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        roles = response.data["society_roles"]
        self.assertEqual(len(roles), 2)
        self.assertEqual(roles[0]["society_name"], "Green Valley Society")
        self.assertEqual(roles[0]["role"], UserSocietyRole.RoleChoices.FACILITY_MANAGER)
        self.assertEqual(roles[0]["role_display"], "Facility Manager")
        self.assertEqual(roles[1]["society_name"], "Lake View Society")
        self.assertEqual(roles[1]["role"], UserSocietyRole.RoleChoices.MEMBER)

    def test_platform_admin_flag_reflected_in_profile(self):
        admin_user = User.objects.create_user(
            username="anil",
            password="admin-password",
            is_platform_admin=True,
        )
        self.client.force_authenticate(user=admin_user)
        response = self.client.get("/api/accounts/me/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_platform_admin"])
        self.assertEqual(response.data["society_roles"], [])


class SchemaDocsTests(APITestCase):

    def test_openapi_schema_and_swagger_ui_accessible(self):
        schema_res = self.client.get("/api/schema/")
        self.assertEqual(schema_res.status_code, status.HTTP_200_OK)
        self.assertIn("Society Management Platform API", str(schema_res.content))

        docs_res = self.client.get("/api/docs/")
        self.assertEqual(docs_res.status_code, status.HTTP_200_OK)

        redoc_res = self.client.get("/api/redoc/")
        self.assertEqual(redoc_res.status_code, status.HTTP_200_OK)
