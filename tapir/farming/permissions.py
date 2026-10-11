from rest_framework import permissions

from tapir.farming.app_entry import is_farming_enabled
from tapir.wirgarten.constants import Permission


class IsFarmingEnabled(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_farming_enabled()


class HasFarmingViewPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm(Permission.Farming.VIEW)


class HasFarmingManagePermission(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm(Permission.Farming.MANAGE)


class FarmingViewOrManageForWrites(permissions.BasePermission):
    """Read access with farming.view, write access only with farming.manage."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user.has_perm(Permission.Farming.VIEW)
        return request.user.has_perm(Permission.Farming.MANAGE)


FARMING_READ_PERMISSIONS = [
    permissions.IsAuthenticated,
    IsFarmingEnabled,
    FarmingViewOrManageForWrites,
]
FARMING_MANAGE_PERMISSIONS = [
    permissions.IsAuthenticated,
    IsFarmingEnabled,
    HasFarmingManagePermission,
]
