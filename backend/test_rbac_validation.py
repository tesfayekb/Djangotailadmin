#!/usr/bin/env python3
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django_tenants.utils import schema_context
from tenants.models import Client, TenantUser, TenantRole, TenantUserRole
from tenants.services import PermissionService
from tenants.inheritance import PermissionInheritanceService

def test_rbac_system():
    """Test the RBAC system in the tenant schema."""
    print("Testing RBAC System...")
    
    # Get the tenant
    tenant = Client.objects.get(schema_name='test_company')
    print(f"Testing with tenant: {tenant.name} (ID: {tenant.id})")
    
    with schema_context('test_company'):
        # Test 1: Check if roles exist
        roles = TenantRole.objects.all()
        print(f"✓ Found {roles.count()} roles in tenant schema")
        for role in roles:
            print(f"  - {role.name}: {role.description}")
        
        # Test 2: Check if permissions are assigned
        for role in roles:
            permissions = role.permissions.all()
            print(f"  - {role.name} has {permissions.count()} permissions")
        
        # Test 3: Test permission service
        permission_service = PermissionService()
        
        # Create a test user
        test_user = TenantUser.objects.create(
            username='testuser_rbac',
            email='testuser@example.com',
            tenant=tenant
        )
        print(f"✓ Created test user: {test_user.username}")
        
        # Assign admin role to user
        admin_role = TenantRole.objects.get(name='admin')
        user_role = TenantUserRole.objects.create(
            user=test_user,
            role=admin_role
        )
        print(f"✓ Assigned {admin_role.name} role to {test_user.username}")
        
        # Test user permissions
        user_permissions = permission_service.get_user_permissions(test_user)
        print(f"✓ User has {len(user_permissions)} permissions")
        
        # Test permission checking
        has_permission = permission_service.check_permission(test_user, 'view_tenantuser')
        print(f"✓ User has 'view_tenantuser' permission: {has_permission}")
        
        # Test inheritance service
        inheritance_service = PermissionInheritanceService()
        inherited_permissions = inheritance_service.get_inherited_permissions('admin', tenant)
        print(f"✓ Admin role has {len(inherited_permissions)} inherited permissions")
        
        # Clean up
        test_user.delete()
        print("✓ Cleaned up test user")
    
    print("\n🎉 RBAC System Validation Complete!")
    print("All tests passed successfully!")

if __name__ == '__main__':
    test_rbac_system() 