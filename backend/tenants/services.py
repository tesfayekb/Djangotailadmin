from guardian.shortcuts import assign_perm, remove_perm, get_perms
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from .models import TenantRole, TenantUserRole, TenantUser

class PermissionService:
    def __init__(self):
        self.content_types = {}
    
    def get_content_type(self, model):
        """Get or create content type for model."""
        if model not in self.content_types:
            self.content_types[model] = ContentType.objects.get_for_model(model)
        return self.content_types[model]
    
    def assign_permission_to_role(self, role, permission_name, model):
        """Assign permission to role."""
        content_type = self.get_content_type(model)
        permission, created = Permission.objects.get_or_create(
            codename=permission_name,
            content_type=content_type,
            defaults={'name': permission_name.replace('_', ' ').title()}
        )
        role.permissions.add(permission)
        return permission
    
    def assign_role_to_user(self, user, role, assigned_by=None):
        """Assign role to user."""
        user_role, created = TenantUserRole.objects.get_or_create(
            user=user,
            role=role,
            defaults={'assigned_by': assigned_by}
        )
        return user_role
    
    def get_user_permissions(self, user, obj=None):
        """Get all permissions for user."""
        if obj:
            return get_perms(user, obj)
        else:
            permissions = set()
            for user_role in user.tenantuserrole_set.all():
                permissions.update(user_role.role.permissions.all())
            return permissions
    
    def check_permission(self, user, permission_name, obj=None):
        """Check if user has specific permission."""
        if obj:
            return user.has_perm(permission_name, obj)
        else:
            # Check user's roles for the specific permission
            user_permissions = self.get_user_permissions(user)
            for permission in user_permissions:
                if permission.codename == permission_name:
                    return True
            return False
    
    def remove_role_from_user(self, user, role):
        """Remove role from user."""
        try:
            user_role = TenantUserRole.objects.get(user=user, role=role)
            user_role.delete()
            return True
        except TenantUserRole.DoesNotExist:
            return False
    
    def get_user_roles(self, user):
        """Get all roles for a user."""
        return TenantUserRole.objects.filter(user=user).select_related('role')
    
    def get_role_users(self, role):
        """Get all users for a role."""
        return TenantUserRole.objects.filter(role=role).select_related('user')
    
    def create_system_roles(self, tenant):
        """Create default system roles for a tenant."""
        roles_data = [
            {
                'name': 'admin',
                'description': 'Full administrative access',
                'is_system_role': True
            },
            {
                'name': 'manager',
                'description': 'Manager access with limited admin capabilities',
                'is_system_role': True
            },
            {
                'name': 'user',
                'description': 'Standard user access',
                'is_system_role': True
            }
        ]
        
        created_roles = []
        for role_data in roles_data:
            role, created = TenantRole.objects.get_or_create(
                name=role_data['name'],
                tenant_id=tenant.id,
                defaults=role_data
            )
            created_roles.append(role)
        
        return created_roles 