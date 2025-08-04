from rest_framework import permissions
from guardian.shortcuts import get_perms
from .models import TenantUser, TenantRole
from .services import PermissionService

class TenantPermission(permissions.BasePermission):
    """
    Custom permission class for tenant-aware permission checking.
    Integrates with Guardian for object-level permissions.
    """
    
    def has_permission(self, request, view):
        """Check if user has permission for the view."""
        # Allow superusers and tenant admins
        if request.user.is_superuser or getattr(request.user, 'is_tenant_admin', False):
            return True
        
        # Check for specific permission requirements
        required_permission = getattr(view, 'required_permission', None)
        if required_permission:
            permission_service = PermissionService()
            return permission_service.check_permission(request.user, required_permission)
        
        return True
    
    def has_object_permission(self, request, view, obj):
        """Check if user has permission for the specific object."""
        # Allow superusers and tenant admins
        if request.user.is_superuser or getattr(request.user, 'is_tenant_admin', False):
            return True
        
        # Check if object belongs to user's tenant
        if hasattr(obj, 'tenant') and hasattr(request.user, 'tenant'):
            if obj.tenant != request.user.tenant:
                return False
        
        # Check for specific object permission
        required_permission = getattr(view, 'required_object_permission', None)
        if required_permission:
            permission_service = PermissionService()
            return permission_service.check_permission(request.user, required_permission, obj)
        
        return True


class RoleBasedPermission(permissions.BasePermission):
    """
    Permission class that checks if user has specific roles.
    """
    
    def has_permission(self, request, view):
        """Check if user has required roles."""
        required_roles = getattr(view, 'required_roles', [])
        if not required_roles:
            return True
        
        # Allow superusers and tenant admins
        if request.user.is_superuser or getattr(request.user, 'is_tenant_admin', False):
            return True
        
        # Check if user has any of the required roles
        user_roles = request.user.tenantuserrole_set.filter(
            role__name__in=required_roles
        ).values_list('role__name', flat=True)
        
        return bool(set(user_roles) & set(required_roles))
    
    def has_object_permission(self, request, view, obj):
        """Check if user has required roles for the object."""
        required_roles = getattr(view, 'required_object_roles', [])
        if not required_roles:
            return True
        
        # Allow superusers and tenant admins
        if request.user.is_superuser or getattr(request.user, 'is_tenant_admin', False):
            return True
        
        # Check if object belongs to user's tenant
        if hasattr(obj, 'tenant') and hasattr(request.user, 'tenant'):
            if obj.tenant != request.user.tenant:
                return False
        
        # Check if user has any of the required roles
        user_roles = request.user.tenantuserrole_set.filter(
            role__name__in=required_roles
        ).values_list('role__name', flat=True)
        
        return bool(set(user_roles) & set(required_roles))


class TenantObjectPermission(permissions.BasePermission):
    """
    Permission class for tenant-scoped object permissions.
    """
    
    def has_permission(self, request, view):
        """Check if user has permission for the view."""
        # Allow superusers and tenant admins
        if request.user.is_superuser or getattr(request.user, 'is_tenant_admin', False):
            return True
        
        # Check for specific permission
        required_permission = getattr(view, 'required_permission', None)
        if required_permission:
            permission_service = PermissionService()
            return permission_service.check_permission(request.user, required_permission)
        
        return True
    
    def has_object_permission(self, request, view, obj):
        """Check if user has permission for the specific object."""
        # Allow superusers and tenant admins
        if request.user.is_superuser or getattr(request.user, 'is_tenant_admin', False):
            return True
        
        # Check if object belongs to user's tenant
        if hasattr(obj, 'tenant') and hasattr(request.user, 'tenant'):
            if obj.tenant != request.user.tenant:
                return False
        
        # Check for specific object permission
        required_permission = getattr(view, 'required_object_permission', None)
        if required_permission:
            permission_service = PermissionService()
            return permission_service.check_permission(request.user, required_permission, obj)
        
        return True


class HasTenantPermission(permissions.BasePermission):
    """
    Permission class that checks if user has specific permissions within their tenant.
    """
    
    def has_permission(self, request, view):
        """Check if user has required permissions."""
        required_permissions = getattr(view, 'required_permissions', [])
        if not required_permissions:
            return True
        
        # Allow superusers and tenant admins
        if request.user.is_superuser or getattr(request.user, 'is_tenant_admin', False):
            return True
        
        # Check if user has all required permissions
        permission_service = PermissionService()
        user_permissions = permission_service.get_user_permissions(request.user)
        user_permission_codes = {perm.codename for perm in user_permissions}
        
        return all(perm in user_permission_codes for perm in required_permissions)
    
    def has_object_permission(self, request, view, obj):
        """Check if user has required permissions for the object."""
        required_permissions = getattr(view, 'required_object_permissions', [])
        if not required_permissions:
            return True
        
        # Allow superusers and tenant admins
        if request.user.is_superuser or getattr(request.user, 'is_tenant_admin', False):
            return True
        
        # Check if object belongs to user's tenant
        if hasattr(obj, 'tenant') and hasattr(request.user, 'tenant'):
            if obj.tenant != request.user.tenant:
                return False
        
        # Check if user has all required object permissions
        permission_service = PermissionService()
        for permission in required_permissions:
            if not permission_service.check_permission(request.user, permission, obj):
                return False
        
        return True 