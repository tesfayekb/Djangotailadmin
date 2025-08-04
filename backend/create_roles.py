#!/usr/bin/env python3
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django_tenants.utils import schema_context
from tenants.models import Client, TenantRole
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

# Get the tenant from public schema
tenant = Client.objects.get(schema_name='test_company')
print(f"Tenant from public schema: ID {tenant.id}, Name: {tenant.name}")

# Create roles in tenant schema
with schema_context('test_company'):
    print("Creating roles in test_company schema...")
    
    # Create system roles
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
        print(f"  {'Created' if created else 'Found'} role: {role.name}")
    
    # Assign basic permissions to roles
    from tenants.models import TenantUser
    
    # Get content types for our models
    user_content_type = ContentType.objects.get_for_model(TenantUser)
    role_content_type = ContentType.objects.get_for_model(TenantRole)
    
    # Get basic permissions
    user_permissions = Permission.objects.filter(content_type=user_content_type)
    role_permissions = Permission.objects.filter(content_type=role_content_type)
    
    # Assign permissions based on role
    for role in created_roles:
        if role.name == 'admin':
            # Admin gets all permissions
            role.permissions.set(Permission.objects.all())
            print(f"  Assigned all permissions to {role.name} role")
        elif role.name == 'manager':
            # Manager gets view and change permissions
            manager_permissions = list(user_permissions.filter(
                codename__in=['view_tenantuser', 'change_tenantuser']
            )) + list(role_permissions.filter(
                codename__in=['view_tenantrole', 'view_tenantuserrole']
            ))
            role.permissions.set(manager_permissions)
            print(f"  Assigned {len(manager_permissions)} permissions to {role.name} role")
        elif role.name == 'user':
            # User gets basic view permissions
            user_permissions_list = list(user_permissions.filter(
                codename='view_tenantuser'
            ))
            role.permissions.set(user_permissions_list)
            print(f"  Assigned {len(user_permissions_list)} permissions to {role.name} role")
    
    print("RBAC setup completed successfully!") 