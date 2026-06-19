from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Role


class IsAdmin(BasePermission):
    """Allows access only to Admin (national) users."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class CanSubmitReport(BasePermission):
    """
    Everyone authenticated can read. CMOs and Admins may create reports.
    Only Admins may change a report's status (handled in the viewset).
    Health Officers are read-only.
    """

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == "POST":
            return request.user.role in (Role.ADMIN, Role.CMO)
        # PUT/PATCH/DELETE -> Admin only.
        return request.user.is_admin
