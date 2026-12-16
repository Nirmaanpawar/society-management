from django.utils import timezone
from django.db.models import Q
from rest_framework.permissions import BasePermission

from user_society_roles.models import UserSocietyRole


# Explicit Role Choices alias
RoleChoices = UserSocietyRole.RoleChoices

# Facility management roles (authorized to manage physical buildings and assets)
FACILITY_MANAGER_ROLES = (RoleChoices.FACILITY_MANAGER, "MANAGER")
MANAGER_ROLES = FACILITY_MANAGER_ROLES  # Backward compatibility alias

# Explicit society role groups
LEADERSHIP_ROLES = (RoleChoices.CHAIRMAN, RoleChoices.SECRETARY)
FINANCIAL_ROLES = (RoleChoices.TREASURER, RoleChoices.SECRETARY, RoleChoices.CHAIRMAN)
BILLING_MANAGEMENT_ROLES = FACILITY_MANAGER_ROLES + FINANCIAL_ROLES
GOVERNANCE_MANAGEMENT_ROLES = FACILITY_MANAGER_ROLES + LEADERSHIP_ROLES
TECHNICIAN_ROLES = (RoleChoices.TECHNICIAN,)
WATCHMAN_ROLES = (RoleChoices.WATCHMAN,)
MEMBER_ROLES = (RoleChoices.MEMBER,)
ALL_SOCIETY_ROLES = RoleChoices.values


def is_platform_admin(user):
    """Platform administrators retain access across societies."""
    return bool(user and user.is_authenticated and getattr(user, "is_platform_admin", False))


def active_society_roles(user, roles=None):
    """Return active UserSocietyRole queryset for the given user, filtered by optional roles."""
    if not user or not user.is_authenticated:
        return UserSocietyRole.objects.none()
    today = timezone.localdate()
    queryset = UserSocietyRole.objects.filter(
        user=user,
        start_date__lte=today,
    ).filter(Q(end_date__isnull=True) | Q(end_date__gte=today))
    if roles:
        queryset = queryset.filter(role__in=roles)
    return queryset


def _has_active_role_in_society(user, society, roles=None):
    """Return True for platform admins or users with matching active roles in society."""
    if not user or not user.is_authenticated:
        return False
    if is_platform_admin(user):
        return True
    if not society:
        return False
    return active_society_roles(user, roles).filter(society=society).exists()


def can_manage_society(user, society):
    """
    Check if the user is a platform admin or has an active facility manager role in this society.
    Note: Chairman/Secretary/Treasurer/Member do NOT automatically have facility manager rights.
    """
    return _has_active_role_in_society(user, society, FACILITY_MANAGER_ROLES)


def can_manage_billing(user, society):
    """
    Check if the user is a platform admin, facility manager, or financial officer
    (Treasurer, Secretary, Chairman) in this society.
    """
    return _has_active_role_in_society(user, society, BILLING_MANAGEMENT_ROLES)


def can_manage_governance(user, society):
    """
    Check if the user is a platform admin, facility manager, chairman, or secretary
    in this society.
    """
    return _has_active_role_in_society(user, society, GOVERNANCE_MANAGEMENT_ROLES)


def has_society_role(user, society, roles=None):
    """Check if the user has any active role (or matching specific roles) in the given society."""
    if not user or not user.is_authenticated:
        return False
    if is_platform_admin(user):
        return True
    if not society:
        return False
    return active_society_roles(user, roles).filter(society=society).exists()


def society_ids_for(user, roles=None):
    """
    Return society IDs accessible to the user for the given roles.
    Returns None for platform admins to indicate unrestricted access.
    """
    if is_platform_admin(user):
        return None  # None means unrestricted across all societies.
    return active_society_roles(user, roles).values("society_id")


def get_object_society(obj):
    """
    Extract the Society instance from any domain model instance.
    Supports Society, Building, Unit, Asset, Maintenance, Ownership,
    ShareCertificate, Staff, Meeting, Resolution, Payment, MaintenanceCharge,
    PaymentAllocation, etc.
    """
    if obj is None:
        return None
    if hasattr(obj, "society"):
        return obj.society
    if hasattr(obj, "meeting") and obj.meeting:
        return getattr(obj.meeting, "society", None)
    if hasattr(obj, "building") and obj.building:
        return getattr(obj.building, "society", None)
    if hasattr(obj, "asset") and obj.asset:
        building = getattr(obj.asset, "building", None)
        return getattr(building, "society", None) if building else None
    if hasattr(obj, "unit") and obj.unit:
        building = getattr(obj.unit, "building", None)
        return getattr(building, "society", None) if building else None
    if hasattr(obj, "payment") and obj.payment:
        unit = getattr(obj.payment, "unit", None)
        building = getattr(unit, "building", None) if unit else None
        return getattr(building, "society", None) if building else None
    if hasattr(obj, "registration_status"):
        return obj
    return None


class IsPlatformAdmin(BasePermission):
    """Strictly allows only platform-wide administrators."""
    def has_permission(self, request, view):
        return is_platform_admin(request.user)


class IsPlatformAdminOrSocietyReadOnly(BasePermission):
    """
    Platform admins have full CRUD across all societies;
    authenticated users can read societies where they hold an active role.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return is_platform_admin(request.user)

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if is_platform_admin(request.user):
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            society = get_object_society(obj)
            return has_society_role(request.user, society)
        return False


class IsAdminOrManager(BasePermission):
    """
    Allows platform admins and active facility managers.
    Enforces object-level check so a manager from Society A cannot modify objects from Society B.
    """
    def has_permission(self, request, view):
        return is_platform_admin(request.user) or active_society_roles(
            request.user, FACILITY_MANAGER_ROLES
        ).exists()

    def has_object_permission(self, request, view, obj):
        society = get_object_society(obj)
        return can_manage_society(request.user, society)


IsAdminOrFacilityManager = IsAdminOrManager


class IsAuthenticatedReadOnly(BasePermission):
    """
    Read access for authenticated users with a role in the society;
    write/mutation access restricted to facility managers of that society or platform admins.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return is_platform_admin(request.user) or active_society_roles(
            request.user, FACILITY_MANAGER_ROLES
        ).exists()

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        society = get_object_society(obj)
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return is_platform_admin(request.user) or has_society_role(request.user, society)
        return can_manage_society(request.user, society)


class IsMaintenanceUser(BasePermission):
    """Allows platform admins, managers, technicians, and members with an active society role."""
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return is_platform_admin(request.user) or active_society_roles(
            request.user
        ).exists()


class IsMaintenanceEditor(BasePermission):
    """
    Managers can perform all actions.
    Assigned technicians can view and PATCH assigned tickets.
    Reporters (e.g. members) can view (GET) tickets they reported.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return is_platform_admin(request.user) or active_society_roles(
            request.user
        ).exists()

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        society = get_object_society(obj)
        if is_platform_admin(user) or can_manage_society(user, society):
            return True

        # Read-only access for reporter or assigned technician
        if request.method in ("GET", "HEAD", "OPTIONS"):
            if getattr(obj, "reported_by_id", None) == user.id and has_society_role(user, society):
                return True
            is_technician = active_society_roles(user, TECHNICIAN_ROLES).filter(society=society).exists()
            if is_technician and getattr(obj, "assigned_to_id", None) == user.id:
                return True
            return False

        # Technicians can PATCH status/notes only on tickets assigned to them in their society
        if request.method == "PATCH":
            is_technician = active_society_roles(user, TECHNICIAN_ROLES).filter(society=society).exists()
            return is_technician and getattr(obj, "assigned_to_id", None) == user.id

        return False


class IsOwnerOrSocietyManager(BasePermission):
    """
    Platform admins and facility managers can create/manage owner records linked
    to their societies; individual users can read their own linked owner profile.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_platform_admin(user) or active_society_roles(user, FACILITY_MANAGER_ROLES).exists():
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return active_society_roles(user).exists() or hasattr(user, "owner_profile")
        return False

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_platform_admin(user):
            return True
        society_ids = obj.ownerships.values_list("unit__building__society_id", flat=True)
        is_mgr = active_society_roles(user, FACILITY_MANAGER_ROLES).filter(society_id__in=society_ids).exists()
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return is_mgr or getattr(obj, "user_id", None) == user.id
        return is_mgr


class IsOwnershipManagerOrOwnerReadOnly(BasePermission):
    """
    Platform admins and society facility managers can manage unit ownerships;
    owners can read their own ownership records inside their society.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_platform_admin(user) or active_society_roles(user, FACILITY_MANAGER_ROLES).exists():
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return active_society_roles(user).exists()
        return False

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        society = get_object_society(obj)
        if can_manage_society(user, society):
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            owner = getattr(obj, "owner", None)
            return getattr(owner, "user_id", None) == user.id and has_society_role(user, society)
        return False


class IsFinancialManagerOrUnitOwnerReadOnly(BasePermission):
    """
    Platform admins, facility managers, and financial officers (Treasurer, Secretary, Chairman)
    have full CRUD on charges, payments, and allocations within their societies;
    flat owners can read records strictly for units they own.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_platform_admin(user) or active_society_roles(user, BILLING_MANAGEMENT_ROLES).exists():
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return active_society_roles(user).exists()
        return False

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        society = get_object_society(obj)
        if can_manage_billing(user, society):
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            unit = getattr(obj, "unit", None)
            if unit is None and hasattr(obj, "payment") and obj.payment:
                unit = getattr(obj.payment, "unit", None)
            if unit is None:
                return False
            return has_society_role(user, society) and unit.ownerships.filter(owner__user=user).exists()
        return False


class IsGovernanceManagerOrSocietyReadOnly(BasePermission):
    """
    Platform admins, facility managers, chairmen, and secretaries can manage
    meetings and resolutions in their societies; active members have read access.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_platform_admin(user) or active_society_roles(user, GOVERNANCE_MANAGEMENT_ROLES).exists():
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return active_society_roles(user).exists()
        return False

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        society = get_object_society(obj)
        if can_manage_governance(user, society):
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return has_society_role(user, society)
        return False
