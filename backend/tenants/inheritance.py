from django.contrib.auth.models import Permission
from .models import TenantRole

class PermissionInheritanceService:
    def __init__(self):
        self.inheritance_rules = {
            'admin': ['manager', 'user'],
            'manager': ['user'],
            'user': []
        }
    
    def get_inherited_permissions(self, role_name, tenant):
        """Get all permissions including inherited ones."""
        try:
            role = TenantRole.objects.get(name=role_name, tenant_id=tenant.id)
            permissions = set(role.permissions.all())
            
            # Add inherited permissions
            inherited_roles = self.inheritance_rules.get(role_name, [])
            for inherited_role_name in inherited_roles:
                try:
                    inherited_role = TenantRole.objects.get(
                        name=inherited_role_name, 
                        tenant_id=tenant.id
                    )
                    permissions.update(inherited_role.permissions.all())
                except TenantRole.DoesNotExist:
                    continue
            
            return permissions
        except TenantRole.DoesNotExist:
            return set()
    
    def check_inherited_permission(self, user, permission_name):
        """Check if user has permission through inheritance."""
        user_roles = user.tenantuserrole_set.all()
        
        for user_role in user_roles:
            inherited_permissions = self.get_inherited_permissions(
                user_role.role.name,
                user.tenant
            )
            for permission in inherited_permissions:
                if permission.codename == permission_name:
                    return True
        
        return False
    
    def get_role_hierarchy(self, role_name):
        """Get the hierarchy for a specific role."""
        return self.inheritance_rules.get(role_name, [])
    
    def get_all_inherited_roles(self, role_name):
        """Get all roles that inherit from the given role."""
        inherited_roles = []
        for role, inherited_list in self.inheritance_rules.items():
            if role_name in inherited_list:
                inherited_roles.append(role)
        return inherited_roles
    
    def validate_inheritance_chain(self, role_name):
        """Validate that inheritance chain doesn't create cycles."""
        visited = set()
        return self._check_for_cycles(role_name, visited)
    
    def _check_for_cycles(self, role_name, visited):
        """Recursively check for cycles in inheritance."""
        if role_name in visited:
            return False  # Cycle detected
        
        visited.add(role_name)
        inherited_roles = self.inheritance_rules.get(role_name, [])
        
        for inherited_role in inherited_roles:
            if not self._check_for_cycles(inherited_role, visited.copy()):
                return False
        
        return True 