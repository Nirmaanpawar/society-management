from rest_framework.permissions import BasePermission


class IsAdminOrManager(BasePermission):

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

class IsMaintenanceUser(BasePermission):

    def has_permission(self, request, view):

        if not request.user.is_authenticated:
            return False

        return request.user.role in [
            "ADMIN",
            "FACILITY_MANAGER",
            "TECHNICIAN"
        ]

class IsMaintenanceEditor(BasePermission):

    def has_permission(self, request, view):

        if not request.user.is_authenticated:
            return False

        if request.user.role in [
            "ADMIN",
            "FACILITY_MANAGER"
        ]:
            return True

        if request.user.role == "TECHNICIAN":
            return request.method in ["GET", "PATCH"]

        return False

    def has_object_permission(self, request, view, obj):

        if request.user.role in [
            "ADMIN",
            "FACILITY_MANAGER"
        ]:
            return True

        if request.user.role == "TECHNICIAN":
            return (
                request.method == "GET"
                or obj.assigned_to == request.user
            )

        return False