from rest_framework.permissions import BasePermission
from accounts.permissions import IsAdminOrManager as SocietyManagerPermission


class IsAdminOrManager(SocietyManagerPermission):
    pass
