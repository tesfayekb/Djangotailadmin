#!/usr/bin/env python3
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django_tenants.utils import schema_context
from tenants.models import Client
from datetime import date

print("Public schema clients:")
for client in Client.objects.all():
    print(f"  ID: {client.id}, Name: {client.name}, Schema: {client.schema_name}")

print("\nTest Company schema clients:")
with schema_context('test_company'):
    clients = Client.objects.all()
    print(f"Found {clients.count()} clients in test_company schema")
    for client in clients:
        print(f"  ID: {client.id}, Name: {client.name}, Schema: {client.schema_name}")
    
    # Create the missing Client record if needed
    if not clients.exists():
        print("Creating Client record in test_company schema...")
        tenant_client = Client.objects.create(
            id=3,  # Use the same ID as in public schema
            name='Test Company',
            schema_name='test_company',
            paid_until=date(2024, 12, 31),
            on_trial=True,
            created_on=date(2024, 1, 1)
        )
        print(f"Created Client record: ID {tenant_client.id}, Name: {tenant_client.name}") 