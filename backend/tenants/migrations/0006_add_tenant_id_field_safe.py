# Generated manually to handle existing tenant_id columns

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0005_remove_tenant_field'),
    ]

    operations = [
        migrations.RunSQL(
            # Forward SQL: Add tenant_id column only if it doesn't exist
            sql="""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns 
                    WHERE table_name = 'tenants_tenantrole' 
                    AND column_name = 'tenant_id'
                ) THEN
                    ALTER TABLE tenants_tenantrole ADD COLUMN tenant_id integer DEFAULT 1;
                END IF;
            END $$;
            """,
            # Reverse SQL: Remove tenant_id column
            reverse_sql="""
            ALTER TABLE tenants_tenantrole DROP COLUMN IF EXISTS tenant_id;
            """
        ),
    ] 