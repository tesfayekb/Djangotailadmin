#!/usr/bin/env python3
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.db import connection
from django_tenants.utils import schema_context

# Add tenant_id column to tenant schema
with schema_context('test_company'):
    with connection.cursor() as cursor:
        # Check if tenant_id column exists
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'tenants_tenantrole' 
            AND column_name = 'tenant_id'
        """)
        
        if not cursor.fetchone():
            print("Adding tenant_id column to tenants_tenantrole table...")
            cursor.execute("""
                ALTER TABLE tenants_tenantrole 
                ADD COLUMN tenant_id integer DEFAULT 1 NOT NULL
            """)
            print("tenant_id column added successfully!")
        else:
            print("tenant_id column already exists!")
        
        # Check current columns
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'tenants_tenantrole'
            ORDER BY ordinal_position
        """)
        
        columns = cursor.fetchall()
        print("Current columns in tenants_tenantrole:")
        for column in columns:
            print(f"  {column[0]}") 