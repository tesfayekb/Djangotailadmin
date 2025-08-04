from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django_tenants.utils import schema_context
from tenants.models import Client, TenantUser, TenantRole, TenantUserRole
from tenants.services import PermissionService
from tenants.inheritance import PermissionInheritanceService


class RBACTests(TestCase):
    def setUp(self):
        """Set up test data."""
        # Create tenant
        self.tenant = Client.objects.create(
            name='Test Company',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create user
        self.user = TenantUser.objects.create(
            username='testuser',
            email='test@example.com',
            tenant_id=self.tenant.id
        )
        
        # Create role
        self.role = TenantRole.objects.create(
            name='Test Role',
            description='Test role for testing',
            tenant_id=self.tenant.id
        )
    
    def test_role_creation(self):
        """Test that roles can be created."""
        self.assertEqual(self.role.name, 'Test Role')
        self.assertEqual(self.role.tenant_id, self.tenant.id)
    
    def test_permission_assignment(self):
        """Test that permissions can be assigned to roles."""
        permission_service = PermissionService()
        permission = permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        self.assertIn(permission, self.role.permissions.all())
    
    def test_role_assignment(self):
        """Test that roles can be assigned to users."""
        user_role = PermissionService().assign_role_to_user(
            self.user, self.role
        )
        
        self.assertEqual(user_role.user, self.user)
        self.assertEqual(user_role.role, self.role)
    
    def test_user_permissions(self):
        """Test that user permissions are correctly retrieved."""
        # Assign role to user
        user_role = TenantUserRole.objects.create(
            user=self.user,
            role=self.role
        )
        
        # Assign permission to role
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=ContentType.objects.get_for_model(TenantUser)
        )
        self.role.permissions.add(permission)
        
        # Check user permissions
        permission_service = PermissionService()
        user_permissions = permission_service.get_user_permissions(self.user)
        
        self.assertIn(permission, user_permissions)
    
    def test_permission_checking(self):
        """Test that permission checking works correctly."""
        # Assign role to user
        user_role = TenantUserRole.objects.create(
            user=self.user,
            role=self.role
        )
        
        # Assign permission to role
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=ContentType.objects.get_for_model(TenantUser)
        )
        self.role.permissions.add(permission)
        
        # Check permission
        permission_service = PermissionService()
        has_permission = permission_service.check_permission(
            self.user, 'view_tenantuser'
        )
        
        self.assertTrue(has_permission)
    
    def test_role_removal(self):
        """Test that roles can be removed from users."""
        # Assign role to user
        user_role = TenantUserRole.objects.create(
            user=self.user,
            role=self.role
        )
        
        # Remove role
        permission_service = PermissionService()
        success = permission_service.remove_role_from_user(self.user, self.role)
        
        self.assertTrue(success)
        self.assertFalse(
            TenantUserRole.objects.filter(user=self.user, role=self.role).exists()
        )


class PermissionInheritanceTests(TestCase):
    def setUp(self):
        """Set up test data for inheritance tests."""
        self.inheritance_service = PermissionInheritanceService()
        self.tenant = Client.objects.create(
            name='Test Company',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create roles with inheritance
        self.admin_role = TenantRole.objects.create(
            name='admin',
            tenant_id=self.tenant.id
        )
        self.manager_role = TenantRole.objects.create(
            name='manager',
            tenant_id=self.tenant.id
        )
        self.user_role = TenantRole.objects.create(
            name='user',
            tenant_id=self.tenant.id
        )
        
        # Create user
        self.user = TenantUser.objects.create(
            username='testuser',
            email='test@example.com',
            tenant_id=self.tenant.id
        )
    
    def test_permission_inheritance(self):
        """Test that permissions are inherited correctly."""
        # Assign permissions to roles
        user_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=ContentType.objects.get_for_model(TenantUser)
        )
        self.user_role.permissions.add(user_permission)
        
        manager_permission = Permission.objects.get(
            codename='change_tenantuser',
            content_type=ContentType.objects.get_for_model(TenantUser)
        )
        self.manager_role.permissions.add(manager_permission)
        
        # Check inherited permissions for admin
        inherited_permissions = self.inheritance_service.get_inherited_permissions(
            'admin', self.tenant
        )
        
        # Admin should have permissions from manager and user roles
        self.assertIsInstance(inherited_permissions, set)
        self.assertIn(user_permission, inherited_permissions)
        self.assertIn(manager_permission, inherited_permissions)
    
    def test_inherited_permission_checking(self):
        """Test that inherited permissions are checked correctly."""
        # Assign user to admin role
        user_role = TenantUserRole.objects.create(
            user=self.user,
            role=self.admin_role
        )
        
        # Assign permission to user role
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=ContentType.objects.get_for_model(TenantUser)
        )
        self.user_role.permissions.add(permission)
        
        # Check inherited permission
        has_inherited_permission = self.inheritance_service.check_inherited_permission(
            self.user, 'view_tenantuser'
        )
        
        self.assertTrue(has_inherited_permission)


class TenantIsolationTests(TestCase):
    def setUp(self):
        """Set up test data for tenant isolation tests."""
        # Create two tenants
        self.tenant1 = Client.objects.create(
            name='Test Company 1',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.tenant2 = Client.objects.create(
            name='Test Company 2',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create users for each tenant
        self.user1 = TenantUser.objects.create(
            username='user1',
            email='user1@example.com',
            tenant_id=self.tenant1.id
        )
        self.user2 = TenantUser.objects.create(
            username='user2',
            email='user2@example.com',
            tenant_id=self.tenant2.id
        )
        
        # Create roles for each tenant
        self.role1 = TenantRole.objects.create(
            name='Admin',
            description='Admin role for tenant 1',
            tenant_id=self.tenant1.id
        )
        self.role2 = TenantRole.objects.create(
            name='Admin',
            description='Admin role for tenant 2',
            tenant_id=self.tenant2.id
        )
    
    def test_tenant_isolation(self):
        """Test that roles are isolated by tenant."""
        # Users should only see roles from their own tenant
        user1_roles = TenantRole.objects.filter(tenant_id=self.tenant1.id)
        user2_roles = TenantRole.objects.filter(tenant_id=self.tenant2.id)
        
        self.assertEqual(user1_roles.count(), 1)
        self.assertEqual(user2_roles.count(), 1)
        self.assertEqual(user1_roles.first().id, self.role1.id)
        self.assertEqual(user2_roles.first().id, self.role2.id)
    
    def test_cross_tenant_role_assignment(self):
        """Test that users cannot be assigned roles from other tenants."""
        # Try to assign role from tenant2 to user from tenant1
        with self.assertRaises(Exception):
            TenantUserRole.objects.create(
                user=self.user1,
                role=self.role2
            )


class PermissionServiceTests(TestCase):
    def setUp(self):
        """Set up test data for permission service tests."""
        self.permission_service = PermissionService()
        self.tenant = Client.objects.create(
            name='Test Company',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.user = TenantUser.objects.create(
            username='testuser',
            email='test@example.com',
            tenant_id=self.tenant.id
        )
        self.role = TenantRole.objects.create(
            name='Test Role',
            description='Test role',
            tenant_id=self.tenant.id
        )
    
    def test_content_type_caching(self):
        """Test that content types are cached correctly."""
        # Get content type for TenantUser
        content_type1 = self.permission_service.get_content_type(TenantUser)
        content_type2 = self.permission_service.get_content_type(TenantUser)
        
        self.assertEqual(content_type1, content_type2)
        self.assertEqual(content_type1.model, 'tenantuser')
    
    def test_system_roles_creation(self):
        """Test that system roles are created correctly."""
        system_roles = self.permission_service.create_system_roles(self.tenant)
        
        self.assertEqual(len(system_roles), 3)
        role_names = [role.name for role in system_roles]
        self.assertIn('admin', role_names)
        self.assertIn('manager', role_names)
        self.assertIn('user', role_names)
        
        # Check that all roles are system roles
        for role in system_roles:
            self.assertTrue(role.is_system_role)
    
    def test_user_roles_retrieval(self):
        """Test that user roles are retrieved correctly."""
        # Assign role to user
        TenantUserRole.objects.create(
            user=self.user,
            role=self.role
        )
        
        user_roles = self.permission_service.get_user_roles(self.user)
        
        self.assertEqual(user_roles.count(), 1)
        self.assertEqual(user_roles.first().role, self.role)
    
    def test_role_users_retrieval(self):
        """Test that role users are retrieved correctly."""
        # Assign role to user
        TenantUserRole.objects.create(
            user=self.user,
            role=self.role
        )
        
        role_users = self.permission_service.get_role_users(self.role)
        
        self.assertEqual(role_users.count(), 1)
        self.assertEqual(role_users.first().user, self.user) 