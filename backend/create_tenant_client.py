#!/usr/bin/env python3
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django_tenants.utils import schema_context
from tenants.models import Client
from datetime import date

# Get the tenant from public schema
tenant = Client.objects.get(schema_name='test_company')
print(f"Tenant from public schema: ID {tenant.id}, Name: {tenant.name}")

# Create Client record in tenant schema
with schema_context('test_company'):
    # Check if Client record exists
    clients = Client.objects.all()
    print(f"Found {clients.count()} clients in test_company schema")
    
    if not clients.exists():
        print("Creating Client record in test_company schema...")
        # Create the Client record with the same ID as in public schema
        tenant_client = Client.objects.create(
            id=tenant.id,
            name=tenant.name,
            schema_name=tenant.schema_name,
            paid_until=tenant.paid_until,
            on_trial=tenant.on_trial,
            created_on=tenant.created_on
        )
        print(f"Created Client record: ID {tenant_client.id}, Name: {tenant_client.name}")
    else:
        print("Client record already exists in test_company schema")
        for client in clients:
            print(f"  ID: {client.id}, Name: {client.name}, Schema: {client.schema_name}") 