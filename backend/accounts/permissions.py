from rest_framework.permissions import BasePermission


class IsAdminOrFacilityManager(BasePermission):

    def has_permission(self, request, view):

        if not request.user.is_authenticated:
            return False

        return request.user.role in [
            "ADMIN",
            "FACILITY_MANAGER"
        ]


class IsAuthenticatedReadOnly(BasePermission):

    def has_permission(self, request, view):

        if not request.user.is_authenticated:
            return False

        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return True

        return request.user.role in [
            "ADMIN",
            "FACILITY_MANAGER"
        ]