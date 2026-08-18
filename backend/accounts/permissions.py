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

        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return request.user.is_authenticated

        return request.user.role in [
            "ADMIN",
            "FACILITY_MANAGER"
        ]