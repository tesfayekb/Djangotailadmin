#!/usr/bin/env python3
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django_tenants.utils import schema_context
from tenants.models import TenantRole

print("Public schema TenantRole fields:")
for field in TenantRole._meta.fields:
    print(f"  {field.name}: {field.__class__.__name__}")

print("\nTest Company schema TenantRole fields:")
with schema_context('test_company'):
    for field in TenantRole._meta.fields:
        print(f"  {field.name}: {field.__class__.__name__}")
    
    # Try to get TenantRole objects
    try:
        roles = TenantRole.objects.all()
        print(f"Found {roles.count()} TenantRole objects in test_company schema")
    except Exception as e:
        print(f"Error accessing TenantRole in test_company schema: {e}") 