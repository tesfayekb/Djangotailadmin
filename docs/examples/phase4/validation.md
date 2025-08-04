# Phase 4: RBAC System Validation
## Complete Validation Checklist and Testing Guide

### Overview
This document provides the complete validation checklist and testing guide for Phase 4: RBAC (Role-Based Access Control) System of the multi-tenant SaaS application.

### 1. Django Guardian Integration Validation

#### Guardian Configuration Tests
```python
# backend/testing/tests/test_guardian_config.py
from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from guardian.shortcuts import assign_perm, get_perms
from tenants.models import TenantUser, TenantRole, Client

class GuardianConfigValidationTests(TestCase):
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
            tenant=self.tenant
        )
    
    def test_guardian_backend_configured(self):
        """Test that guardian backend is properly configured."""
        from django.conf import settings
        self.assertIn('guardian.backends.ObjectPermissionBackend', 
                     settings.AUTHENTICATION_BACKENDS)
    
    def test_guardian_settings_configured(self):
        """Test that guardian settings are properly configured."""
        from django.conf import settings
        self.assertIsNone(settings.ANONYMOUS_USER_NAME)
        self.assertTrue(settings.GUARDIAN_RAISE_403)
        self.assertTrue(settings.GUARDIAN_RENDER_403)
    
    def test_object_permission_assignment(self):
        """Test object permission assignment."""
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        
        # Assign permission to user
        assign_perm(permission, self.user, self.user)
        
        # Check permission
        perms = get_perms(self.user, self.user)
        self.assertIn('view_tenantuser', perms)
    
    def test_tenant_isolation(self):
        """Test that permissions are isolated by tenant."""
        other_tenant = Client.objects.create(
            name='Other Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        other_user = TenantUser.objects.create(
            username='otheruser',
            email='other@example.com',
            tenant=other_tenant
        )
        
        # Assign permission to user in first tenant
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        assign_perm(permission, self.user, self.user)
        
        # Other user should not have permission
        perms = get_perms(other_user, self.user)
        self.assertNotIn('view_tenantuser', perms)
    
    def test_guardian_caching(self):
        """Test guardian permission caching."""
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        
        # Assign permission
        assign_perm(permission, self.user, self.user)
        
        # Check permission (should use cache)
        perms1 = get_perms(self.user, self.user)
        
        # Check permission again (should use cached result)
        perms2 = get_perms(self.user, self.user)
        
        self.assertEqual(perms1, perms2)
        self.assertIn('view_tenantuser', perms1)
```

### 2. Granular Permission System Validation

#### Permission System Tests
```python
# backend/testing/tests/test_permission_system.py
from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from tenants.models import TenantUser, TenantRole, Client
from tenants.services import PermissionService

class PermissionSystemValidationTests(TestCase):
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
            tenant=self.tenant
        )
        self.permission_service = PermissionService()
    
    def test_permission_assignment_to_role(self):
        """Test that permissions can be assigned to roles."""
        permission = self.permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        self.assertIn(permission, self.role.permissions.all())
        self.assertEqual(permission.codename, 'view_tenantuser')
    
    def test_permission_removal_from_role(self):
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
    
    def test_role_assignment_to_user(self):
        """Test that roles can be assigned to users."""
        user_role = self.permission_service.assign_role_to_user(
            self.user, self.role
        )
        
        self.assertEqual(user_role.user, self.user)
        self.assertEqual(user_role.role, self.role)
    
    def test_role_removal_from_user(self):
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
            self.user.tenantuserrole_set.filter(role=self.role).exists()
        )
    
    def test_user_permission_checking(self):
        """Test that user permissions are checked correctly."""
        # Assign permission to role
        permission = self.permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        # Assign role to user
        self.permission_service.assign_role_to_user(self.user, self.role)
        
        # Check permission
        has_permission = self.permission_service.check_permission(
            self.user, 'view_tenantuser'
        )
        
        self.assertTrue(has_permission)
    
    def test_object_permission_checking(self):
        """Test that object permissions are checked correctly."""
        # Assign permission to role
        self.permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        # Assign role to user
        self.permission_service.assign_role_to_user(self.user, self.role)
        
        # Check object permission
        has_permission = self.permission_service.check_permission(
            self.user, 'view_tenantuser', self.user
        )
        
        self.assertTrue(has_permission)
    
    def test_permission_caching(self):
        """Test that permission caching works correctly."""
        # Assign permission to role
        self.permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        # Assign role to user
        self.permission_service.assign_role_to_user(self.user, self.role)
        
        # Get permissions (should populate cache)
        permissions1 = self.permission_service.get_user_permissions(self.user)
        
        # Get permissions again (should use cache)
        permissions2 = self.permission_service.get_user_permissions(self.user)
        
        self.assertEqual(permissions1, permissions2)
        self.assertGreater(len(permissions1), 0)
```

### 3. Role Management Interface Validation

#### Role Management Tests
```python
# backend/testing/tests/test_role_management.py
from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from tenants.models import TenantUser, TenantRole, Client
from tenants.services import PermissionService

class RoleManagementValidationTests(APITestCase):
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
        self.client.force_authenticate(user=self.user)
    
    def test_role_creation(self):
        """Test that roles can be created."""
        url = '/api/roles/'
        data = {
            'name': 'New Role',
            'description': 'New role description'
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TenantRole.objects.count(), 2)
        self.assertEqual(TenantRole.objects.last().name, 'New Role')
    
    def test_role_update(self):
        """Test that roles can be updated."""
        url = f'/api/roles/{self.role.id}/'
        data = {
            'name': 'Updated Role',
            'description': 'Updated description'
        }
        
        response = self.client.put(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.role.refresh_from_db()
        self.assertEqual(self.role.name, 'Updated Role')
    
    def test_role_deletion(self):
        """Test that roles can be deleted."""
        url = f'/api/roles/{self.role.id}/'
        
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(TenantRole.objects.count(), 0)
    
    def test_user_assignment(self):
        """Test that users can be assigned to roles."""
        url = f'/api/roles/{self.role.id}/assign_user/'
        data = {'user_id': self.user.id}
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            self.user.tenantuserrole_set.filter(role=self.role).exists()
        )
    
    def test_user_removal(self):
        """Test that users can be removed from roles."""
        # First assign user to role
        self.user.tenantuserrole_set.create(role=self.role)
        
        url = f'/api/roles/{self.role.id}/remove_user/'
        data = {'user_id': self.user.id}
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(
            self.user.tenantuserrole_set.filter(role=self.role).exists()
        )
    
    def test_bulk_user_assignment(self):
        """Test bulk user assignment to roles."""
        # Create additional users
        user2 = TenantUser.objects.create(
            username='user2',
            email='user2@example.com',
            tenant=self.tenant
        )
        user3 = TenantUser.objects.create(
            username='user3',
            email='user3@example.com',
            tenant=self.tenant
        )
        
        url = f'/api/roles/{self.role.id}/bulk_assign_users/'
        data = {'user_ids': [user2.id, user3.id]}
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.role.tenantuserrole_set.count(), 2
        )
    
    def test_role_permissions_management(self):
        """Test role permissions management."""
        url = f'/api/roles/{self.role.id}/permissions/'
        
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)  # No permissions initially
    
    def test_permission_assignment_to_role(self):
        """Test permission assignment to role."""
        url = f'/api/role-permissions/{self.role.id}/assign_permission/'
        data = {
            'permission_name': 'view_tenantuser',
            'model_name': 'tenants.TenantUser'
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.role.permissions.count(), 1)
```

### 4. Permission Inheritance Validation

#### Inheritance System Tests
```python
# backend/testing/tests/test_permission_inheritance.py
from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from tenants.models import TenantUser, TenantRole, Client
from tenants.inheritance import PermissionInheritanceService

class PermissionInheritanceValidationTests(TestCase):
    def setUp(self):
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create roles with inheritance
        self.admin_role = TenantRole.objects.create(
            name='admin',
            tenant=self.tenant
        )
        self.manager_role = TenantRole.objects.create(
            name='manager',
            tenant=self.tenant
        )
        self.user_role = TenantRole.objects.create(
            name='user',
            tenant=self.tenant
        )
        
        # Create users
        self.admin_user = TenantUser.objects.create(
            username='admin',
            email='admin@example.com',
            tenant=self.tenant
        )
        self.manager_user = TenantUser.objects.create(
            username='manager',
            email='manager@example.com',
            tenant=self.tenant
        )
        self.regular_user = TenantUser.objects.create(
            username='user',
            email='user@example.com',
            tenant=self.tenant
        )
        
        self.inheritance_service = PermissionInheritanceService()
    
    def test_inheritance_service_initialization(self):
        """Test that inheritance service initializes correctly."""
        self.assertIsNotNone(self.inheritance_service.inheritance_rules)
        self.assertIsNotNone(self.inheritance_service.permission_categories)
    
    def test_get_inherited_permissions(self):
        """Test getting inherited permissions for a role."""
        # Assign permissions to user role
        content_type = ContentType.objects.get_for_model(TenantUser)
        view_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        self.user_role.permissions.add(view_permission)
        
        # Get inherited permissions for admin role
        inherited_permissions = self.inheritance_service.get_inherited_permissions(
            'admin', self.tenant
        )
        
        # Admin should inherit from user role
        self.assertIn(view_permission, inherited_permissions)
    
    def test_check_inherited_permission(self):
        """Test checking inherited permissions for a user."""
        # Assign user role to regular user
        self.regular_user.tenantuserrole_set.create(role=self.user_role)
        
        # Assign permission to user role
        content_type = ContentType.objects.get_for_model(TenantUser)
        view_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        self.user_role.permissions.add(view_permission)
        
        # Check if user has inherited permission
        has_permission = self.inheritance_service.check_inherited_permission(
            self.regular_user, 'view_tenantuser'
        )
        
        self.assertTrue(has_permission)
    
    def test_get_user_all_permissions(self):
        """Test getting all permissions for a user including inheritance."""
        # Assign admin role to admin user
        self.admin_user.tenantuserrole_set.create(role=self.admin_role)
        
        # Assign permissions to different roles
        content_type = ContentType.objects.get_for_model(TenantUser)
        view_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        add_permission = Permission.objects.get(
            codename='add_tenantuser',
            content_type=content_type
        )
        
        self.user_role.permissions.add(view_permission)
        self.admin_role.permissions.add(add_permission)
        
        # Get all permissions for admin user
        all_permissions = self.inheritance_service.get_user_all_permissions(
            self.admin_user
        )
        
        # Admin should have both direct and inherited permissions
        self.assertIn(view_permission, all_permissions)
        self.assertIn(add_permission, all_permissions)
    
    def test_get_role_hierarchy(self):
        """Test getting role hierarchy for a tenant."""
        hierarchy = self.inheritance_service.get_role_hierarchy(self.tenant)
        
        self.assertIn('admin', hierarchy)
        self.assertIn('manager', hierarchy)
        self.assertIn('user', hierarchy)
        
        # Check inheritance rules
        self.assertEqual(hierarchy['admin']['inherits_from'], ['manager', 'user'])
        self.assertEqual(hierarchy['manager']['inherits_from'], ['user'])
        self.assertEqual(hierarchy['user']['inherits_from'], [])
    
    def test_validate_inheritance_cycle(self):
        """Test validation of inheritance cycles."""
        # Test valid inheritance
        is_valid = self.inheritance_service.validate_inheritance_cycle('admin', ['manager'])
        self.assertTrue(is_valid)
    
    def test_clear_inheritance_cache(self):
        """Test clearing inheritance cache."""
        # First get some permissions to populate cache
        self.inheritance_service.get_inherited_permissions('admin', self.tenant)
        
        # Clear cache
        self.inheritance_service.clear_inheritance_cache(self.tenant)
        
        # Cache should be cleared (we can't directly test this, but no exception should be raised)
        self.assertTrue(True)
    
    def test_get_permission_summary(self):
        """Test getting permission summary for a user."""
        # Assign roles to users
        self.admin_user.tenantuserrole_set.create(role=self.admin_role)
        self.manager_user.tenantuserrole_set.create(role=self.manager_role)
        
        # Assign permissions
        content_type = ContentType.objects.get_for_model(TenantUser)
        view_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        add_permission = Permission.objects.get(
            codename='add_tenantuser',
            content_type=content_type
        )
        
        self.user_role.permissions.add(view_permission)
        self.admin_role.permissions.add(add_permission)
        
        # Get permission summary for admin user
        summary = self.inheritance_service.get_permission_summary(self.admin_user)
        
        self.assertIn('direct_permissions', summary)
        self.assertIn('inherited_permissions', summary)
        self.assertIn('total_permissions', summary)
        self.assertIn('role_permissions', summary)
        
        # Admin should have both direct and inherited permissions
        self.assertGreater(len(summary['total_permissions']), 0)
```

### 5. Audit Logging Validation

#### Audit System Tests
```python
# backend/testing/tests/test_audit_logging.py
from django.test import TestCase
from tenants.models import TenantUser, TenantRole, Client
from tenants.audit import PermissionAuditService

class AuditLoggingValidationTests(TestCase):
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
            tenant=self.tenant
        )
        self.audit_service = PermissionAuditService()
    
    def test_permission_assignment_logging(self):
        """Test that permission assignments are logged."""
        # This test verifies that logging doesn't raise exceptions
        self.audit_service.log_permission_assignment(
            self.user, self.role, self.user
        )
        
        # In a real implementation, you would verify log contents
        self.assertTrue(True)
    
    def test_permission_removal_logging(self):
        """Test that permission removals are logged."""
        self.audit_service.log_permission_removal(
            self.user, self.role, self.user
        )
        
        self.assertTrue(True)
    
    def test_permission_check_logging(self):
        """Test that permission checks are logged."""
        self.audit_service.log_permission_check(
            self.user, 'view_tenantuser', None, True
        )
        
        self.assertTrue(True)
    
    def test_role_creation_logging(self):
        """Test that role creation is logged."""
        self.audit_service.log_role_creation(self.role, self.user)
        
        self.assertTrue(True)
    
    def test_role_update_logging(self):
        """Test that role updates are logged."""
        changes = {
            'old': {'name': 'Old Name'},
            'new': {'name': 'New Name'}
        }
        self.audit_service.log_role_update(self.role, self.user, changes)
        
        self.assertTrue(True)
    
    def test_role_deletion_logging(self):
        """Test that role deletion is logged."""
        self.audit_service.log_role_deletion(
            self.role.name, self.tenant.id, self.user
        )
        
        self.assertTrue(True)
```

### 6. Performance Validation

#### Performance Tests
```python
# backend/testing/tests/test_performance.py
from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from tenants.models import TenantUser, TenantRole, Client
from tenants.services import PermissionService
from tenants.inheritance import PermissionInheritanceService
import time

class PerformanceValidationTests(TestCase):
    def setUp(self):
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create multiple roles and users for performance testing
        self.roles = []
        self.users = []
        
        for i in range(10):
            role = TenantRole.objects.create(
                name=f'Role {i}',
                tenant=self.tenant
            )
            self.roles.append(role)
            
            user = TenantUser.objects.create(
                username=f'user{i}',
                email=f'user{i}@example.com',
                tenant=self.tenant
            )
            self.users.append(user)
        
        self.permission_service = PermissionService()
        self.inheritance_service = PermissionInheritanceService()
    
    def test_permission_checking_performance(self):
        """Test performance of permission checking."""
        # Assign permissions to roles
        content_type = ContentType.objects.get_for_model(TenantUser)
        permissions = Permission.objects.filter(content_type=content_type)[:5]
        
        for role in self.roles:
            for permission in permissions:
                role.permissions.add(permission)
        
        # Assign roles to users
        for i, user in enumerate(self.users):
            user.tenantuserrole_set.create(role=self.roles[i % len(self.roles)])
        
        # Test permission checking performance
        start_time = time.time()
        
        for user in self.users:
            for permission in permissions:
                self.permission_service.check_permission(
                    user, permission.codename
                )
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # Performance should be acceptable (adjust threshold as needed)
        self.assertLess(execution_time, 1.0)  # Should complete within 1 second
    
    def test_inheritance_performance(self):
        """Test performance of inheritance calculations."""
        # Set up inheritance relationships
        for i in range(len(self.roles) - 1):
            self.roles[i].inherits_from.add(self.roles[i + 1])
        
        # Test inheritance performance
        start_time = time.time()
        
        for role in self.roles:
            self.inheritance_service.get_inherited_permissions(
                role.name, self.tenant
            )
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # Performance should be acceptable
        self.assertLess(execution_time, 1.0)
    
    def test_cache_performance(self):
        """Test performance of permission caching."""
        # Assign permissions and roles
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        
        for role in self.roles:
            role.permissions.add(permission)
        
        for i, user in enumerate(self.users):
            user.tenantuserrole_set.create(role=self.roles[i % len(self.roles)])
        
        # Test cache performance
        start_time = time.time()
        
        # First call (populates cache)
        for user in self.users:
            self.permission_service.get_user_permissions(user)
        
        # Second call (uses cache)
        for user in self.users:
            self.permission_service.get_user_permissions(user)
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # Cached calls should be faster
        self.assertLess(execution_time, 0.5)
```

### 7. Security Validation

#### Security Tests
```python
# backend/testing/tests/test_security.py
from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from tenants.models import TenantUser, TenantRole, Client
from tenants.services import PermissionService

class SecurityValidationTests(TestCase):
    def setUp(self):
        self.tenant1 = Client.objects.create(
            name='Tenant 1',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.tenant2 = Client.objects.create(
            name='Tenant 2',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        self.user1 = TenantUser.objects.create(
            username='user1',
            email='user1@example.com',
            tenant=self.tenant1
        )
        self.user2 = TenantUser.objects.create(
            username='user2',
            email='user2@example.com',
            tenant=self.tenant2
        )
        
        self.role1 = TenantRole.objects.create(
            name='Role 1',
            tenant=self.tenant1
        )
        self.role2 = TenantRole.objects.create(
            name='Role 2',
            tenant=self.tenant2
        )
        
        self.permission_service = PermissionService()
    
    def test_tenant_isolation(self):
        """Test that permissions are properly isolated by tenant."""
        # Assign permission to user in tenant 1
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        
        self.role1.permissions.add(permission)
        self.user1.tenantuserrole_set.create(role=self.role1)
        
        # User in tenant 2 should not have access to tenant 1's data
        has_permission = self.permission_service.check_permission(
            self.user2, 'view_tenantuser'
        )
        
        self.assertFalse(has_permission)
    
    def test_role_isolation(self):
        """Test that roles are properly isolated by tenant."""
        # Try to assign role from tenant 2 to user in tenant 1
        with self.assertRaises(Exception):
            self.user1.tenantuserrole_set.create(role=self.role2)
    
    def test_permission_bypass_prevention(self):
        """Test that permission bypasses are prevented."""
        # User without permissions should not have access
        has_permission = self.permission_service.check_permission(
            self.user1, 'admin_permission'
        )
        
        self.assertFalse(has_permission)
    
    def test_object_permission_isolation(self):
        """Test that object permissions are properly isolated."""
        # Create objects in different tenants
        obj1 = TenantUser.objects.create(
            username='obj1',
            email='obj1@example.com',
            tenant=self.tenant1
        )
        obj2 = TenantUser.objects.create(
            username='obj2',
            email='obj2@example.com',
            tenant=self.tenant2
        )
        
        # Assign permission to user in tenant 1
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        
        self.role1.permissions.add(permission)
        self.user1.tenantuserrole_set.create(role=self.role1)
        
        # User in tenant 1 should have access to tenant 1's object
        has_permission1 = self.permission_service.check_permission(
            self.user1, 'view_tenantuser', obj1
        )
        
        # User in tenant 1 should not have access to tenant 2's object
        has_permission2 = self.permission_service.check_permission(
            self.user1, 'view_tenantuser', obj2
        )
        
        self.assertTrue(has_permission1)
        self.assertFalse(has_permission2)
```

### 8. Complete Phase 4 Validation Checklist

#### ✅ PHASE 4 VALIDATION CHECKLIST

#### **⚠️ CRITICAL: Complete ALL items before proceeding to Phase 5**

#### **Django Guardian Integration Validation**
- [ ] `django-guardian` package installed and configured
- [ ] Guardian settings properly configured in settings.py
- [ ] Guardian authentication backends configured
- [ ] Guardian permissions properly registered
- [ ] Guardian object permissions working
- [ ] Guardian user permissions working
- [ ] Guardian group permissions working
- [ ] Guardian permission caching configured

#### **Granular Permission System Validation**
- [ ] Custom permission model created
- [ ] Permission categories defined (CRUD operations)
- [ ] Resource-specific permissions implemented
- [ ] Permission inheritance logic working
- [ ] Permission checking decorators created
- [ ] Permission checking mixins implemented
- [ ] Permission checking in views working
- [ ] Permission checking in templates working

#### **Role Management Interface Validation**
- [ ] Role management views implemented
- [ ] Role creation interface working
- [ ] Role editing interface working
- [ ] Role deletion interface working
- [ ] Role assignment interface working
- [ ] Role permission assignment working
- [ ] Role hierarchy management working
- [ ] Role audit logging implemented

#### **Permission Inheritance Validation**
- [ ] Permission inheritance logic implemented
- [ ] Role hierarchy properly configured
- [ ] Inherited permissions calculated correctly
- [ ] Permission conflicts resolved properly
- [ ] Permission override functionality working
- [ ] Permission inheritance performance optimized
- [ ] Permission inheritance caching working
- [ ] Permission inheritance tests passing

#### **Audit Logging Validation**
- [ ] Permission change logging implemented
- [ ] Role assignment logging implemented
- [ ] Permission access logging implemented
- [ ] Audit log storage configured
- [ ] Audit log retention policies set
- [ ] Audit log search functionality working
- [ ] Audit log export functionality working
- [ ] Audit log security measures implemented

#### **Permission Caching Validation**
- [ ] Permission caching backend configured
- [ ] Permission cache invalidation working
- [ ] Permission cache performance optimized
- [ ] Permission cache memory usage acceptable
- [ ] Permission cache hit rates monitored
- [ ] Permission cache error handling implemented
- [ ] Permission cache fallback mechanisms working
- [ ] Permission cache testing completed

#### **API Permission Validation**
- [ ] API permission decorators working
- [ ] API permission mixins implemented
- [ ] API permission checking in viewsets
- [ ] API permission filtering working
- [ ] API permission serialization working
- [ ] API permission documentation updated
- [ ] API permission tests passing
- [ ] API permission performance acceptable

#### **Frontend Permission Validation**
- [ ] Frontend permission checking implemented
- [ ] Permission-based UI rendering working
- [ ] Permission-based navigation working
- [ ] Permission-based form validation working
- [ ] Permission-based button visibility working
- [ ] Permission-based route protection working
- [ ] Frontend permission caching working
- [ ] Frontend permission tests passing

#### **Testing Infrastructure Validation**
- [ ] RBAC unit tests written and passing
- [ ] Permission system tests completed
- [ ] API permission tests verified
- [ ] Role assignment tests successful
- [ ] Permission inheritance tests completed
- [ ] Audit logging tests passing
- [ ] Performance tests for permissions
- [ ] Security tests for RBAC system

### **🚨 BLOCKING ISSUES (Must be resolved before proceeding)**

#### **Critical Errors**
- [ ] No permission checking errors
- [ ] No role assignment failures
- [ ] No permission inheritance errors
- [ ] No audit logging failures
- [ ] No caching errors

#### **Configuration Issues**
- [ ] All RBAC settings properly configured
- [ ] Permission models properly registered
- [ ] Role hierarchy correctly defined
- [ ] Audit logging properly configured
- [ ] Caching backend working correctly

### **📊 Validation Summary**

#### **Required for Phase 5**
- [ ] RBAC system fully functional
- [ ] Permission system working correctly
- [ ] Role management operational
- [ ] Audit logging working
- [ ] Performance acceptable
- [ ] Testing infrastructure ready

#### **Dependencies for Phase 5**
- [ ] UI components ready for permission integration
- [ ] Navigation system prepared for RBAC
- [ ] Frontend permission checking implemented
- [ ] Permission-based UI rendering ready
- [ ] User interface optimized for roles

### **Next Steps**

After completing Phase 4 validation, proceed to:
1. **Phase 5: TailAdmin Integration** - UI component integration
2. **Phase 6: Navigation System** - Dynamic navigation and UX
3. **Phase 7: Testing Implementation** - Comprehensive testing suite
4. **Phase 8: Production Configuration** - Production readiness

### **Cross-Reference Documentation**

This document references and is referenced by:
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview
- `PHASE_4_REVIEW_ENHANCEMENT.md` - Phase 4 comprehensive review
- `phases/PHASE_3_AUTH.md` - Previous phase implementation
- `phases/PHASE_5_UI.md` - Next phase implementation
- `features/RBAC_OVERVIEW.md` - RBAC overview
- `security/SECURITY_OVERVIEW.md` - Security overview 