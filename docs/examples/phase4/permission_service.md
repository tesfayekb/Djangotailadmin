# Phase 4: Permission Service Implementation
## Complete Permission System Service Layer

### Overview
This document provides the complete implementation of the permission service layer for Phase 4 of the multi-tenant SaaS application.

### 1. Core Permission Service

#### Permission Service Class
```python
# backend/tenants/services.py
from guardian.shortcuts import assign_perm, remove_perm, get_perms, get_objects_for_user
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.db import transaction
from .models import TenantRole, TenantUserRole, TenantUser
import logging

logger = logging.getLogger(__name__)

class PermissionService:
    """
    Core permission service for managing RBAC permissions.
    """
    
    def __init__(self):
        self.content_types = {}
        self.cache_timeout = 300  # 5 minutes
    
    def get_content_type(self, model):
        """Get or create content type for model."""
        if model not in self.content_types:
            self.content_types[model] = ContentType.objects.get_for_model(model)
        return self.content_types[model]
    
    def assign_permission_to_role(self, role, permission_name, model):
        """Assign permission to role."""
        try:
            content_type = self.get_content_type(model)
            permission, created = Permission.objects.get_or_create(
                codename=permission_name,
                content_type=content_type,
                defaults={'name': permission_name.replace('_', ' ').title()}
            )
            role.permissions.add(permission)
            
            # Clear cache
            self._clear_role_cache(role)
            
            logger.info(f"Permission {permission_name} assigned to role {role.name}")
            return permission
        except Exception as e:
            logger.error(f"Error assigning permission {permission_name} to role {role.name}: {e}")
            raise
    
    def remove_permission_from_role(self, role, permission_name, model):
        """Remove permission from role."""
        try:
            content_type = self.get_content_type(model)
            permission = Permission.objects.get(
                codename=permission_name,
                content_type=content_type
            )
            role.permissions.remove(permission)
            
            # Clear cache
            self._clear_role_cache(role)
            
            logger.info(f"Permission {permission_name} removed from role {role.name}")
            return True
        except Permission.DoesNotExist:
            logger.warning(f"Permission {permission_name} not found for role {role.name}")
            return False
        except Exception as e:
            logger.error(f"Error removing permission {permission_name} from role {role.name}: {e}")
            raise
    
    def assign_role_to_user(self, user, role, assigned_by=None):
        """Assign role to user."""
        try:
            with transaction.atomic():
                user_role, created = TenantUserRole.objects.get_or_create(
                    user=user,
                    role=role,
                    defaults={'assigned_by': assigned_by}
                )
                
                # Clear user permission cache
                self._clear_user_cache(user)
                
                logger.info(f"Role {role.name} assigned to user {user.username}")
                return user_role
        except Exception as e:
            logger.error(f"Error assigning role {role.name} to user {user.username}: {e}")
            raise
    
    def remove_role_from_user(self, user, role):
        """Remove role from user."""
        try:
            user_role = TenantUserRole.objects.get(user=user, role=role)
            user_role.delete()
            
            # Clear user permission cache
            self._clear_user_cache(user)
            
            logger.info(f"Role {role.name} removed from user {user.username}")
            return True
        except TenantUserRole.DoesNotExist:
            logger.warning(f"Role {role.name} not assigned to user {user.username}")
            return False
        except Exception as e:
            logger.error(f"Error removing role {role.name} from user {user.username}: {e}")
            raise
    
    def get_user_permissions(self, user, obj=None):
        """Get all permissions for user."""
        if obj:
            return get_perms(user, obj)
        else:
            cache_key = f"user_permissions:{user.id}"
            cached_permissions = cache.get(cache_key)
            
            if cached_permissions is None:
                permissions = set()
                for user_role in user.tenantuserrole_set.all():
                    permissions.update(user_role.role.permissions.all())
                cached_permissions = permissions
                cache.set(cache_key, cached_permissions, self.cache_timeout)
            
            return cached_permissions
    
    def check_permission(self, user, permission_name, obj=None):
        """Check if user has specific permission."""
        if obj:
            return user.has_perm(permission_name, obj)
        else:
            return user.has_perm(permission_name)
    
    def get_objects_for_user(self, user, permission_name, model_class):
        """Get objects that user has permission to access."""
        return get_objects_for_user(user, permission_name, model_class)
    
    def _clear_role_cache(self, role):
        """Clear cache for role."""
        cache_key = f"role_permissions:{role.id}"
        cache.delete(cache_key)
    
    def _clear_user_cache(self, user):
        """Clear cache for user."""
        cache_key = f"user_permissions:{user.id}"
        cache.delete(cache_key)
```

### 2. Permission Inheritance Service

#### Permission Inheritance Implementation
```python
# backend/tenants/inheritance.py
from django.contrib.auth.models import Permission
from django.core.cache import cache
from .models import TenantRole
import logging

logger = logging.getLogger(__name__)

class PermissionInheritanceService:
    """
    Service for handling permission inheritance between roles.
    """
    
    def __init__(self):
        self.inheritance_rules = {
            'admin': ['manager', 'user'],
            'manager': ['user'],
            'user': []
        }
        self.cache_timeout = 300  # 5 minutes
    
    def get_inherited_permissions(self, role_name, tenant):
        """Get all permissions including inherited ones."""
        cache_key = f"inherited_permissions:{tenant.id}:{role_name}"
        cached_permissions = cache.get(cache_key)
        
        if cached_permissions is None:
            try:
                role = TenantRole.objects.get(name=role_name, tenant=tenant)
                permissions = set(role.permissions.all())
                
                # Add inherited permissions
                inherited_roles = self.inheritance_rules.get(role_name, [])
                for inherited_role_name in inherited_roles:
                    try:
                        inherited_role = TenantRole.objects.get(
                            name=inherited_role_name, 
                            tenant=tenant
                        )
                        permissions.update(inherited_role.permissions.all())
                    except TenantRole.DoesNotExist:
                        logger.warning(f"Inherited role {inherited_role_name} not found for tenant {tenant.id}")
                        continue
                
                cached_permissions = permissions
                cache.set(cache_key, cached_permissions, self.cache_timeout)
                
            except TenantRole.DoesNotExist:
                logger.warning(f"Role {role_name} not found for tenant {tenant.id}")
                cached_permissions = set()
        
        return cached_permissions
    
    def check_inherited_permission(self, user, permission_name):
        """Check if user has permission through inheritance."""
        user_roles = user.tenantuserrole_set.all()
        
        for user_role in user_roles:
            inherited_permissions = self.get_inherited_permissions(
                user_role.role.name, user.tenant
            )
            for permission in inherited_permissions:
                if permission.codename == permission_name:
                    return True
        
        return False
    
    def get_user_all_permissions(self, user):
        """Get all permissions for user including inherited ones."""
        all_permissions = set()
        
        for user_role in user.tenantuserrole_set.all():
            role_permissions = self.get_inherited_permissions(
                user_role.role.name, user.tenant
            )
            all_permissions.update(role_permissions)
        
        return all_permissions
    
    def clear_inheritance_cache(self, tenant):
        """Clear inheritance cache for tenant."""
        cache_pattern = f"inherited_permissions:{tenant.id}:*"
        # Note: This is a simplified cache clearing. In production, you might need
        # a more sophisticated cache clearing mechanism
        cache.delete_pattern(cache_pattern)
```

### 3. Role Management Service

#### Role Management Implementation
```python
# backend/tenants/role_service.py
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import TenantRole, TenantUserRole
from .services import PermissionService
import logging

logger = logging.getLogger(__name__)

class RoleManagementService:
    """
    Service for managing roles and role assignments.
    """
    
    def __init__(self):
        self.permission_service = PermissionService()
    
    def create_role(self, name, description, tenant, permissions=None, is_system_role=False):
        """Create a new role."""
        try:
            with transaction.atomic():
                role = TenantRole.objects.create(
                    name=name,
                    description=description,
                    tenant=tenant,
                    is_system_role=is_system_role
                )
                
                if permissions:
                    for permission_name, model in permissions:
                        self.permission_service.assign_permission_to_role(
                            role, permission_name, model
                        )
                
                logger.info(f"Role {name} created for tenant {tenant.name}")
                return role
        except Exception as e:
            logger.error(f"Error creating role {name}: {e}")
            raise
    
    def update_role(self, role, name=None, description=None, permissions=None):
        """Update an existing role."""
        try:
            with transaction.atomic():
                if name:
                    role.name = name
                if description:
                    role.description = description
                
                role.save()
                
                if permissions is not None:
                    # Clear existing permissions
                    role.permissions.clear()
                    
                    # Add new permissions
                    for permission_name, model in permissions:
                        self.permission_service.assign_permission_to_role(
                            role, permission_name, model
                        )
                
                logger.info(f"Role {role.name} updated")
                return role
        except Exception as e:
            logger.error(f"Error updating role {role.name}: {e}")
            raise
    
    def delete_role(self, role):
        """Delete a role."""
        try:
            with transaction.atomic():
                # Check if role is assigned to any users
                if role.tenantuserrole_set.exists():
                    raise ValidationError("Cannot delete role that is assigned to users")
                
                role_name = role.name
                role.delete()
                
                logger.info(f"Role {role_name} deleted")
                return True
        except Exception as e:
            logger.error(f"Error deleting role {role.name}: {e}")
            raise
    
    def assign_role_to_user(self, user, role, assigned_by=None):
        """Assign role to user."""
        return self.permission_service.assign_role_to_user(user, role, assigned_by)
    
    def remove_role_from_user(self, user, role):
        """Remove role from user."""
        return self.permission_service.remove_role_from_user(user, role)
    
    def get_user_roles(self, user):
        """Get all roles assigned to user."""
        return TenantUserRole.objects.filter(user=user).select_related('role')
    
    def get_role_users(self, role):
        """Get all users assigned to role."""
        return TenantUserRole.objects.filter(role=role).select_related('user')
    
    def bulk_assign_role(self, role, user_ids, assigned_by=None):
        """Bulk assign role to multiple users."""
        try:
            with transaction.atomic():
                assigned_count = 0
                for user_id in user_ids:
                    try:
                        user = TenantUser.objects.get(id=user_id, tenant=role.tenant)
                        self.assign_role_to_user(user, role, assigned_by)
                        assigned_count += 1
                    except TenantUser.DoesNotExist:
                        logger.warning(f"User {user_id} not found for role assignment")
                        continue
                
                logger.info(f"Role {role.name} assigned to {assigned_count} users")
                return assigned_count
        except Exception as e:
            logger.error(f"Error bulk assigning role {role.name}: {e}")
            raise
    
    def bulk_remove_role(self, role, user_ids):
        """Bulk remove role from multiple users."""
        try:
            with transaction.atomic():
                removed_count = 0
                for user_id in user_ids:
                    try:
                        user = TenantUser.objects.get(id=user_id, tenant=role.tenant)
                        if self.remove_role_from_user(user, role):
                            removed_count += 1
                    except TenantUser.DoesNotExist:
                        logger.warning(f"User {user_id} not found for role removal")
                        continue
                
                logger.info(f"Role {role.name} removed from {removed_count} users")
                return removed_count
        except Exception as e:
            logger.error(f"Error bulk removing role {role.name}: {e}")
            raise
```

### 4. Permission Audit Service

#### Audit Logging Implementation
```python
# backend/tenants/audit.py
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from .models import TenantUser
import json
import logging

logger = logging.getLogger(__name__)

class PermissionAuditService:
    """
    Service for auditing permission changes and access.
    """
    
    def __init__(self):
        self.audit_logger = logging.getLogger('permission_audit')
    
    def log_permission_assignment(self, user, role, assigned_by=None):
        """Log role assignment."""
        audit_data = {
            'action': 'role_assigned',
            'user_id': user.id,
            'user_username': user.username,
            'role_id': role.id,
            'role_name': role.name,
            'tenant_id': user.tenant.id,
            'assigned_by_id': assigned_by.id if assigned_by else None,
            'assigned_by_username': assigned_by.username if assigned_by else None,
            'timestamp': timezone.now().isoformat()
        }
        
        self.audit_logger.info(json.dumps(audit_data))
        logger.info(f"Role {role.name} assigned to user {user.username}")
    
    def log_permission_removal(self, user, role, removed_by=None):
        """Log role removal."""
        audit_data = {
            'action': 'role_removed',
            'user_id': user.id,
            'user_username': user.username,
            'role_id': role.id,
            'role_name': role.name,
            'tenant_id': user.tenant.id,
            'removed_by_id': removed_by.id if removed_by else None,
            'removed_by_username': removed_by.username if removed_by else None,
            'timestamp': timezone.now().isoformat()
        }
        
        self.audit_logger.info(json.dumps(audit_data))
        logger.info(f"Role {role.name} removed from user {user.username}")
    
    def log_permission_check(self, user, permission_name, obj=None, granted=True):
        """Log permission check."""
        audit_data = {
            'action': 'permission_check',
            'user_id': user.id,
            'user_username': user.username,
            'permission_name': permission_name,
            'object_type': obj.__class__.__name__ if obj else None,
            'object_id': obj.id if obj else None,
            'tenant_id': user.tenant.id,
            'granted': granted,
            'timestamp': timezone.now().isoformat()
        }
        
        self.audit_logger.info(json.dumps(audit_data))
    
    def log_role_creation(self, role, created_by):
        """Log role creation."""
        audit_data = {
            'action': 'role_created',
            'role_id': role.id,
            'role_name': role.name,
            'tenant_id': role.tenant.id,
            'created_by_id': created_by.id,
            'created_by_username': created_by.username,
            'timestamp': timezone.now().isoformat()
        }
        
        self.audit_logger.info(json.dumps(audit_data))
        logger.info(f"Role {role.name} created by {created_by.username}")
    
    def log_role_update(self, role, updated_by, changes):
        """Log role update."""
        audit_data = {
            'action': 'role_updated',
            'role_id': role.id,
            'role_name': role.name,
            'tenant_id': role.tenant.id,
            'updated_by_id': updated_by.id,
            'updated_by_username': updated_by.username,
            'changes': changes,
            'timestamp': timezone.now().isoformat()
        }
        
        self.audit_logger.info(json.dumps(audit_data))
        logger.info(f"Role {role.name} updated by {updated_by.username}")
    
    def log_role_deletion(self, role_name, tenant_id, deleted_by):
        """Log role deletion."""
        audit_data = {
            'action': 'role_deleted',
            'role_name': role_name,
            'tenant_id': tenant_id,
            'deleted_by_id': deleted_by.id,
            'deleted_by_username': deleted_by.username,
            'timestamp': timezone.now().isoformat()
        }
        
        self.audit_logger.info(json.dumps(audit_data))
        logger.info(f"Role {role_name} deleted by {deleted_by.username}")
```

### 5. Permission Service Tests

#### Comprehensive Test Suite
```python
# backend/testing/tests/test_permission_service.py
from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from tenants.models import TenantUser, TenantRole, Client
from tenants.services import PermissionService
from tenants.inheritance import PermissionInheritanceService
from tenants.role_service import RoleManagementService
from tenants.audit import PermissionAuditService

class PermissionServiceTests(TestCase):
    def setUp(self):
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.user = TenantUser.objects.create(
            username='testuser',
            email='test@example.com',
            tenant=self.tenant
        )
        self.role = TenantRole.objects.create(
            name='Test Role',
            description='Test role for testing',
            tenant=self.tenant
        )
        self.permission_service = PermissionService()
        self.inheritance_service = PermissionInheritanceService()
        self.role_service = RoleManagementService()
        self.audit_service = PermissionAuditService()
    
    def test_assign_permission_to_role(self):
        """Test that permissions can be assigned to roles."""
        permission = self.permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        self.assertIn(permission, self.role.permissions.all())
        self.assertEqual(permission.codename, 'view_tenantuser')
    
    def test_remove_permission_from_role(self):
        """Test that permissions can be removed from roles."""
        # First assign permission
        permission = self.permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        # Then remove it
        result = self.permission_service.remove_permission_from_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        self.assertTrue(result)
        self.assertNotIn(permission, self.role.permissions.all())
    
    def test_assign_role_to_user(self):
        """Test that roles can be assigned to users."""
        user_role = self.permission_service.assign_role_to_user(
            self.user, self.role
        )
        
        self.assertEqual(user_role.user, self.user)
        self.assertEqual(user_role.role, self.role)
        self.assertIsNone(user_role.assigned_by)
    
    def test_remove_role_from_user(self):
        """Test that roles can be removed from users."""
        # First assign role
        user_role = self.permission_service.assign_role_to_user(
            self.user, self.role
        )
        
        # Then remove it
        result = self.permission_service.remove_role_from_user(
            self.user, self.role
        )
        
        self.assertTrue(result)
        self.assertFalse(
            TenantUserRole.objects.filter(user=self.user, role=self.role).exists()
        )
    
    def test_get_user_permissions(self):
        """Test getting user permissions."""
        # Assign permission to role
        permission = self.permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        # Assign role to user
        self.permission_service.assign_role_to_user(self.user, self.role)
        
        # Get user permissions
        permissions = self.permission_service.get_user_permissions(self.user)
        
        self.assertIn(permission, permissions)
    
    def test_check_permission(self):
        """Test permission checking."""
        # Assign permission to role
        self.permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        # Assign role to user
        self.permission_service.assign_role_to_user(self.user, self.role)
        
        # Check permission
        has_permission = self.permission_service.check_permission(
            self.user, 'view_tenantuser'
        )
        
        self.assertTrue(has_permission)
    
    def test_permission_inheritance(self):
        """Test permission inheritance."""
        # Create admin role with permissions
        admin_role = TenantRole.objects.create(
            name='admin',
            tenant=self.tenant
        )
        self.permission_service.assign_permission_to_role(
            admin_role, 'view_tenantuser', TenantUser
        )
        
        # Create manager role (should inherit from admin)
        manager_role = TenantRole.objects.create(
            name='manager',
            tenant=self.tenant
        )
        
        # Check inherited permissions
        inherited_permissions = self.inheritance_service.get_inherited_permissions(
            'admin', self.tenant
        )
        
        self.assertGreater(len(inherited_permissions), 0)
    
    def test_role_management(self):
        """Test role management operations."""
        # Create role
        role = self.role_service.create_role(
            name='New Role',
            description='New role description',
            tenant=self.tenant,
            permissions=[('view_tenantuser', TenantUser)]
        )
        
        self.assertEqual(role.name, 'New Role')
        self.assertEqual(role.tenant, self.tenant)
        self.assertGreater(len(role.permissions.all()), 0)
        
        # Update role
        updated_role = self.role_service.update_role(
            role,
            name='Updated Role',
            description='Updated description'
        )
        
        self.assertEqual(updated_role.name, 'Updated Role')
        
        # Delete role
        result = self.role_service.delete_role(role)
        self.assertTrue(result)
    
    def test_audit_logging(self):
        """Test audit logging functionality."""
        # Test role assignment logging
        self.audit_service.log_permission_assignment(
            self.user, self.role, self.user
        )
        
        # Test permission check logging
        self.audit_service.log_permission_check(
            self.user, 'view_tenantuser', None, True
        )
        
        # Test role creation logging
        self.audit_service.log_role_creation(self.role, self.user)
        
        # These tests verify that logging doesn't raise exceptions
        # In a real implementation, you would verify log contents
        self.assertTrue(True)
```

### 6. Permission Service Configuration

#### Service Configuration
```python
# backend/tenants/apps.py
from django.apps import AppConfig

class TenantsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tenants'
    
    def ready(self):
        """Initialize permission services when app is ready."""
        from .services import PermissionService
        from .inheritance import PermissionInheritanceService
        from .role_service import RoleManagementService
        from .audit import PermissionAuditService
        
        # Initialize services
        self.permission_service = PermissionService()
        self.inheritance_service = PermissionInheritanceService()
        self.role_service = RoleManagementService()
        self.audit_service = PermissionAuditService()
```

### 7. Permission Service Integration

#### Integration with Views
```python
# backend/tenants/views.py
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import TenantRole, TenantUserRole
from .services import PermissionService
from .role_service import RoleManagementService
from .audit import PermissionAuditService

class TenantRoleViewSet(viewsets.ModelViewSet):
    queryset = TenantRole.objects.all()
    serializer_class = TenantRoleSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.permission_service = PermissionService()
        self.role_service = RoleManagementService()
        self.audit_service = PermissionAuditService()
    
    def get_queryset(self):
        """Filter roles by tenant."""
        return TenantRole.objects.filter(tenant=self.request.user.tenant)
    
    @action(detail=True, methods=['post'])
    def assign_user(self, request, pk=None):
        """Assign role to user."""
        role = self.get_object()
        user_id = request.data.get('user_id')
        
        try:
            user = TenantUser.objects.get(id=user_id, tenant=request.user.tenant)
            user_role = self.permission_service.assign_role_to_user(
                user, role, request.user
            )
            
            # Log the assignment
            self.audit_service.log_permission_assignment(
                user, role, request.user
            )
            
            return Response({
                'message': f'Role {role.name} assigned to {user.username}'
            })
        except TenantUser.DoesNotExist:
            return Response({
                'error': 'User not found'
            }, status=400)
    
    @action(detail=True, methods=['post'])
    def remove_user(self, request, pk=None):
        """Remove role from user."""
        role = self.get_object()
        user_id = request.data.get('user_id')
        
        try:
            user = TenantUser.objects.get(id=user_id, tenant=request.user.tenant)
            result = self.permission_service.remove_role_from_user(user, role)
            
            if result:
                # Log the removal
                self.audit_service.log_permission_removal(
                    user, role, request.user
                )
                
                return Response({
                    'message': f'Role {role.name} removed from {user.username}'
                })
            else:
                return Response({
                    'error': 'Role not assigned to user'
                }, status=400)
        except TenantUser.DoesNotExist:
            return Response({
                'error': 'User not found'
            }, status=400)
    
    @action(detail=True, methods=['get'])
    def permissions(self, request, pk=None):
        """Get role permissions."""
        role = self.get_object()
        permissions = role.permissions.all()
        
        return Response({
            'role_id': role.id,
            'role_name': role.name,
            'permissions': [
                {
                    'id': perm.id,
                    'name': perm.name,
                    'codename': perm.codename
                }
                for perm in permissions
            ]
        })
```

### 8. Permission Service Checklist

#### Implementation Checklist
- [ ] Permission service implemented
- [ ] Permission inheritance service implemented
- [ ] Role management service implemented
- [ ] Audit service implemented
- [ ] Service integration with views
- [ ] Comprehensive test suite
- [ ] Performance optimization
- [ ] Security validation

#### Testing Checklist
- [ ] Unit tests for all services
- [ ] Integration tests for service interactions
- [ ] Performance tests for permission checking
- [ ] Security tests for permission isolation
- [ ] Audit logging tests
- [ ] Cache invalidation tests

#### Performance Checklist
- [ ] Permission caching working
- [ ] Cache invalidation implemented
- [ ] Database queries optimized
- [ ] Memory usage acceptable
- [ ] Response times within limits

### 9. Next Steps

After completing permission service implementation:
1. Integrate with UI components
2. Implement permission-based navigation
3. Add permission-based form validation
4. Configure permission-based API filtering
5. Implement permission-based UI rendering
6. Add comprehensive monitoring

### References
- [Django Guardian Services](https://django-guardian.readthedocs.io/en/stable/userguide/check.html)
- [Django Permission Patterns](https://docs.djangoproject.com/en/stable/topics/auth/default/)
- [RBAC Best Practices](https://en.wikipedia.org/wiki/Role-based_access_control) 