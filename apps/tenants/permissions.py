from rest_framework import permissions
from .models import Membership

class HasTenantHeader(permissions.BasePermission):
    """Checks whether the request contains a valid X-Tenant-ID header."""
    message = "It is necessary to send a valid 'X-Tenant-ID' in the request header."
    def has_permission(self, request, view):
        return bool(getattr(request, 'tenant', None))

class IsTenantAdminOrOwner(permissions.BasePermission):
    """Only OWNER or ADMIN will give permission to invite member or delete project."""
    message = "Your role must be ADMIN or OWNER for this action."
    def has_permission(self, request, view):
        role = getattr(request, 'tenant_role', None)
        return role in [Membership.Role.OWNER, Membership.Role.ADMIN]

class CanWriteTenantData(permissions.BasePermission):
    """VIEWER role will get only read-only access; OWNER, ADMIN, MEMBER can edit."""
    message = "Viewers are not allowed to modify data."

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS: # GET, HEAD, OPTIONS
            return True
        role = getattr(request, 'tenant_role', None)
        return role in [Membership.Role.OWNER, Membership.Role.ADMIN, Membership.Role.MEMBER]
