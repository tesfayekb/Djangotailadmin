# Generated manually to fix TenantUser foreign key issue

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0006_add_tenant_id_field_safe'),
    ]

    operations = [
        migrations.AlterUniqueTogether(
            name='tenantuser',
            unique_together=set(),
        ),
        migrations.RunSQL(
            # Forward SQL: Add tenant_id column to TenantUser only if it doesn't exist
            sql="""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns 
                    WHERE table_name = 'tenants_tenantuser' 
                    AND column_name = 'tenant_id'
                ) THEN
                    ALTER TABLE tenants_tenantuser ADD COLUMN tenant_id integer NULL;
                END IF;
            END $$;
            """,
            # Reverse SQL: Remove tenant_id column
            reverse_sql="""
            ALTER TABLE tenants_tenantuser DROP COLUMN IF EXISTS tenant_id;
            """
        ),
        migrations.AlterUniqueTogether(
            name='tenantuser',
            unique_together={('username', 'tenant_id')},
        ),
        migrations.RunSQL(
            # Forward SQL: Remove tenant column from TenantUser
            sql="""
            ALTER TABLE tenants_tenantuser DROP COLUMN IF EXISTS tenant_id_old;
            """,
            # Reverse SQL: Add tenant column back
            reverse_sql="""
            ALTER TABLE tenants_tenantuser ADD COLUMN tenant_id_old integer NULL;
            """
        ),
    ] 