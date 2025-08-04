# Database Migration Sequences
## Complete Database Migration Strategy for Multi-Tenant SaaS Implementation

### Overview

This document provides a comprehensive database migration strategy for implementing the multi-tenant SaaS application from Phase 1 to Phase 10. It defines migration sequences, rollback procedures, and data integrity strategies.

**📚 Related Documentation:**
- `IMPLEMENTATION_DEPENDENCIES_MAP.md` - Implementation dependencies
- `ENVIRONMENT_CONFIGURATION_GUIDE.md` - Environment configuration guide
- `CODING_STANDARDS_PATTERNS.md` - Coding standards and patterns

### **🎯 Migration Philosophy**

#### **Why Migration Strategy Matters**
1. **Data Integrity**: Ensure data consistency across migrations
2. **Zero Downtime**: Minimize service interruption during migrations
3. **Rollback Safety**: Ability to revert changes safely
4. **Multi-Tenant Support**: Handle tenant-specific migrations
5. **Performance**: Optimize migration execution time

#### **Migration Types**
- **Schema Migrations**: Database structure changes
- **Data Migrations**: Data transformation and seeding
- **Tenant Migrations**: Tenant-specific schema changes
- **Rollback Migrations**: Reversion procedures

---

## **📋 PHASE-BY-PHASE MIGRATION STRATEGY**

### **Phase 1: Foundation Migrations**

#### **1.1 Initial Project Setup**
**Key Migration Areas:**
- Django project initialization
- Core app migrations
- Basic model creation
- Initial data seeding

**Essential Initial Migration:**
```python
# core/migrations/0001_initial.py
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    
    dependencies = []
    
    operations = [
        migrations.CreateModel(
            name='BaseModel',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={
                'abstract': True,
            },
        ),
    ]
```

#### **1.2 Core Settings Migration**
**Key Migration Areas:**
- Django settings configuration
- Database connection setup
- Static file configuration
- Basic security settings

**Essential Settings Migration:**
```python
# core/migrations/0002_core_settings.py
from django.db import migrations

def create_core_settings(apps, schema_editor):
    from django.conf import settings
    
    # Create core settings if needed
    pass

def reverse_core_settings(apps, schema_editor):
    # Reverse core settings
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('core', '0001_initial'),
    ]
    
    operations = [
        migrations.RunPython(create_core_settings, reverse_core_settings),
    ]
```

### **Phase 2: Multi-Tenant Migrations**

#### **2.1 Tenant Model Migrations**
**Key Migration Areas:**
- Client model creation
- Domain model creation
- Tenant relationship setup
- Initial tenant data

**Essential Tenant Migration:**
```python
# tenants/migrations/0001_initial_tenant_models.py
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    
    dependencies = [
        ('core', '0002_core_settings'),
    ]
    
    operations = [
        migrations.CreateModel(
            name='Client',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('paid_until', models.DateField()),
                ('on_trial', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('is_active', models.BooleanField(default=True)),
            ],
        ),
        migrations.CreateModel(
            name='Domain',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('domain', models.CharField(max_length=253, unique=True)),
                ('is_primary', models.BooleanField(default=False)),
                ('tenant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='domains', to='tenants.client')),
            ],
        ),
    ]
```

#### **2.2 Initial Tenant Data Migration**
**Key Migration Areas:**
- Public tenant creation
- Default domain setup
- System roles creation
- Initial user setup

**Essential Data Migration:**
```python
# tenants/migrations/0002_initial_tenant_data.py
from django.db import migrations

def create_initial_tenant(apps, schema_editor):
    Client = apps.get_model('tenants', 'Client')
    Domain = apps.get_model('tenants', 'Domain')
    
    # Create public tenant
    public_tenant = Client.objects.create(
        name='Public',
        paid_until='2025-12-31',
        on_trial=False
    )
    
    # Create public domain
    Domain.objects.create(
        domain='localhost',
        tenant=public_tenant,
        is_primary=True
    )

def reverse_initial_tenant(apps, schema_editor):
    Client = apps.get_model('tenants', 'Client')
    Domain = apps.get_model('tenants', 'Domain')
    
    Domain.objects.filter(domain='localhost').delete()
    Client.objects.filter(name='Public').delete()

class Migration(migrations.Migration):
    dependencies = [
        ('tenants', '0001_initial_tenant_models'),
    ]
    
    operations = [
        migrations.RunPython(create_initial_tenant, reverse_initial_tenant),
    ]
```

### **Phase 3: Authentication Migrations**

#### **3.1 User Model Migrations**
**Key Migration Areas:**
- Custom user model creation
- Tenant user relationship
- User authentication fields
- Password validation

**Essential User Migration:**
```python
# tenants/migrations/0003_tenant_user_model.py
from django.db import migrations, models
import django.contrib.auth.models
import django.contrib.auth.validators
import django.utils.timezone

class Migration(migrations.Migration):
    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('tenants', '0002_initial_tenant_data'),
    ]
    
    operations = [
        migrations.CreateModel(
            name='TenantUser',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
                ('username', models.CharField(error_messages={'unique': 'A user with that username already exists.'}, help_text='Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.', max_length=150, unique=True, validators=[django.contrib.auth.validators.UnicodeUsernameValidator()], verbose_name='username')),
                ('first_name', models.CharField(blank=True, max_length=150, verbose_name='first name')),
                ('last_name', models.CharField(blank=True, max_length=150, verbose_name='last name')),
                ('email', models.EmailField(blank=True, max_length=254, verbose_name='email address')),
                ('is_staff', models.BooleanField(default=False, help_text='Designates whether the user can log into this admin site.', verbose_name='staff status')),
                ('is_active', models.BooleanField(default=True, help_text='Designates whether this user should be treated as active. Unselect this instead of deleting accounts.', verbose_name='active')),
                ('date_joined', models.DateTimeField(default=django.utils.timezone.now, verbose_name='date joined')),
                ('is_tenant_admin', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('tenant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='users', to='tenants.client')),
                ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.group', verbose_name='groups')),
                ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.permission', verbose_name='user permissions')),
            ],
            options={
                'verbose_name': 'user',
                'verbose_name_plural': 'users',
                'abstract': False,
            },
            managers=[
                ('objects', django.contrib.auth.models.UserManager()),
            ],
        ),
    ]
```

#### **3.2 Authentication Data Migration**
**Key Migration Areas:**
- Superuser creation
- Default permissions setup
- Authentication tokens
- Session configuration

**Essential Auth Data Migration:**
```python
# tenants/migrations/0004_authentication_data.py
from django.db import migrations
from django.contrib.auth.hashers import make_password

def create_superuser(apps, schema_editor):
    TenantUser = apps.get_model('tenants', 'TenantUser')
    Client = apps.get_model('tenants', 'Client')
    
    # Get public tenant
    public_tenant = Client.objects.get(name='Public')
    
    # Create superuser
    TenantUser.objects.create(
        username='admin',
        email='admin@example.com',
        password=make_password('admin123'),
        is_superuser=True,
        is_staff=True,
        is_active=True,
        tenant=public_tenant
    )

def reverse_superuser(apps, schema_editor):
    TenantUser = apps.get_model('tenants', 'TenantUser')
    TenantUser.objects.filter(username='admin').delete()

class Migration(migrations.Migration):
    dependencies = [
        ('tenants', '0003_tenant_user_model'),
    ]
    
    operations = [
        migrations.RunPython(create_superuser, reverse_superuser),
    ]
```

### **Phase 4: RBAC Migrations**

#### **4.1 Role Model Migrations**
**Key Migration Areas:**
- TenantRole model creation
- Permission relationships
- Role hierarchy setup
- Default roles creation

**Essential Role Migration:**
```python
# tenants/migrations/0005_rbac_models.py
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('tenants', '0004_authentication_data'),
    ]
    
    operations = [
        migrations.CreateModel(
            name='TenantRole',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=50)),
                ('description', models.TextField(blank=True)),
                ('is_system_role', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('is_active', models.BooleanField(default=True)),
                ('permissions', models.ManyToManyField(blank=True, to='auth.permission')),
                ('tenant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='roles', to='tenants.client')),
            ],
            options={
                'unique_together': {('name', 'tenant')},
            },
        ),
        migrations.AddField(
            model_name='tenantuser',
            name='roles',
            field=models.ManyToManyField(blank=True, related_name='users', to='tenants.tenantrole'),
        ),
    ]
```

#### **4.2 Default Roles Migration**
**Key Migration Areas:**
- System role creation
- Permission assignment
- Role hierarchy setup
- User role assignment

**Essential Default Roles Migration:**
```python
# tenants/migrations/0006_default_roles.py
from django.db import migrations

def create_default_roles(apps, schema_editor):
    TenantRole = apps.get_model('tenants', 'TenantRole')
    Client = apps.get_model('tenants', 'Client')
    Permission = apps.get_model('auth', 'Permission')
    
    # Get public tenant
    public_tenant = Client.objects.get(name='Public')
    
    # Create default roles
    owner_role = TenantRole.objects.create(
        name='owner',
        description='Full tenant access',
        is_system_role=True,
        tenant=public_tenant
    )
    
    admin_role = TenantRole.objects.create(
        name='admin',
        description='Administrative access',
        is_system_role=True,
        tenant=public_tenant
    )
    
    user_role = TenantRole.objects.create(
        name='user',
        description='Basic user access',
        is_system_role=True,
        tenant=public_tenant
    )
    
    # Assign permissions to roles
    all_permissions = Permission.objects.all()
    owner_role.permissions.set(all_permissions)
    
    # Assign admin role to superuser
    from tenants.models import TenantUser
    superuser = TenantUser.objects.get(username='admin')
    superuser.roles.add(owner_role)

def reverse_default_roles(apps, schema_editor):
    TenantRole = apps.get_model('tenants', 'TenantRole')
    TenantRole.objects.filter(name__in=['owner', 'admin', 'user']).delete()

class Migration(migrations.Migration):
    dependencies = [
        ('tenants', '0005_rbac_models'),
    ]
    
    operations = [
        migrations.RunPython(create_default_roles, reverse_default_roles),
    ]
```

### **Phase 5: UI Migrations**

#### **5.1 Frontend Configuration Migration**
**Key Migration Areas:**
- UI settings storage
- User preferences
- Theme configuration
- Layout settings

**Essential UI Migration:**
```python
# tenants/migrations/0007_ui_configuration.py
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('tenants', '0006_default_roles'),
    ]
    
    operations = [
        migrations.CreateModel(
            name='UserPreference',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('theme', models.CharField(default='light', max_length=20)),
                ('language', models.CharField(default='en', max_length=10)),
                ('timezone', models.CharField(default='UTC', max_length=50)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='preferences', to='tenants.tenantuser')),
            ],
        ),
    ]
```

### **Phase 6+: Advanced Migrations**

#### **6.1 Performance Optimization Migrations**
**Key Migration Areas:**
- Database indexing
- Query optimization
- Partitioning setup
- Performance monitoring

**Essential Performance Migration:**
```python
# tenants/migrations/0008_performance_optimization.py
from django.db import migrations

class Migration(migrations.Migration):
    dependencies = [
        ('tenants', '0007_ui_configuration'),
    ]
    
    operations = [
        migrations.AddIndex(
            model_name='tenantuser',
            index=migrations.Index(fields=['tenant', 'is_active'], name='tenant_user_tenant_active_idx'),
        ),
        migrations.AddIndex(
            model_name='tenantrole',
            index=migrations.Index(fields=['tenant', 'name'], name='tenant_role_tenant_name_idx'),
        ),
        migrations.AddIndex(
            model_name='domain',
            index=migrations.Index(fields=['domain'], name='domain_domain_idx'),
        ),
    ]
```

#### **6.2 Security Enhancement Migrations**
**Key Migration Areas:**
- Security audit fields
- Encryption setup
- Access logging
- Compliance fields

**Essential Security Migration:**
```python
# tenants/migrations/0009_security_enhancement.py
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('tenants', '0008_performance_optimization'),
    ]
    
    operations = [
        migrations.AddField(
            model_name='tenantuser',
            name='last_login_ip',
            field=models.GenericIPAddressField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='tenantuser',
            name='failed_login_attempts',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='tenantuser',
            name='account_locked_until',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
```

---

## **🔧 MIGRATION VALIDATION**

### **Pre-Migration Checks**
```bash
# Check migration status
python manage.py showmigrations

# Validate migration files
python manage.py makemigrations --dry-run

# Test migration plan
python manage.py migrate --plan
```

### **Post-Migration Validation**
```bash
# Run migrations
python manage.py migrate

# Verify migration success
python manage.py showmigrations

# Test database integrity
python manage.py check --database default
```

### **Migration Best Practices**

#### **Migration Safety**
- Always backup before migrations
- Test migrations in staging first
- Use atomic transactions
- Implement rollback procedures

#### **Performance**
- Run migrations during low traffic
- Use database-specific optimizations
- Monitor migration performance
- Batch large data migrations

#### **Multi-Tenant Considerations**
- Handle tenant-specific migrations
- Ensure data isolation
- Test cross-tenant scenarios
- Validate tenant relationships

This migration strategy ensures safe and efficient database evolution across all development phases. 