# Phase 2: Multi-Tenancy Setup
## Essential Multi-Tenancy Configuration for Backend Core

### Overview

This document provides essential multi-tenancy setup examples for Phase 2, optimized for AI context limits.

**📚 Related Documentation:**
- `tenant_models.md` - Tenant model definitions
- `middleware_routing.md` - Middleware and routing
- `admin_config.md` - Admin interface configuration
- `validation.md` - Validation scripts
- `CODING_STANDARDS_PATTERNS.md` - Model standards

### **1. Django Tenants Configuration**

#### **Core Settings Configuration**
```python
# backend/core/settings/base.py
import os
from pathlib import Path
from decouple import config

# Build paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Security settings
SECRET_KEY = config('SECRET_KEY', default='your-secret-key-here')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

# Application definition
INSTALLED_APPS = [
    'django_tenants',  # Must be first
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'guardian',
    'tenants',
    'superadmin',
]

# Middleware
MIDDLEWARE = [
    'django_tenants.middleware.main.TenantMainMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Database configuration
DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': config('DB_NAME', default='saas_db'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default='password'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
    }
}

# Database routers
DATABASE_ROUTERS = (
    'django_tenants.routers.TenantSyncRouter',
)

# Custom user model
AUTH_USER_MODEL = 'tenants.TenantUser'

# Tenant configuration
TENANT_MODEL = "tenants.Client"
TENANT_DOMAIN_MODEL = "tenants.Domain"

# Tenant creation settings
TENANT_CREATION_FAKES_MIGRATIONS = True
```

#### **Development Settings**
```python
# backend/core/settings/development.py
from .base import *

DEBUG = True

# Database for development
DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': 'saas_db',
        'USER': 'postgres',
        'PASSWORD': 'password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

# CORS settings for development
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True

# REST Framework settings
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
}

# Tenant-specific settings
TENANT_LIMIT_SET_CALLS = True
```

### **2. Tenant Models**

#### **Core Tenant Models**
```python
# backend/tenants/models.py
from django.db import models
from django_tenants.models import TenantMixin, DomainMixin
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from core.models import BaseModel

class Client(TenantMixin):
    name = models.CharField(max_length=100)
    paid_until = models.DateField()
    on_trial = models.BooleanField(default=True)
    created_on = models.DateField(auto_now_add=True)
    schema_name = models.CharField(max_length=63, unique=True)
    
    auto_create_schema = True
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.schema_name:
            self.schema_name = self.name.lower().replace(' ', '_')
        super().save(*args, **kwargs)

class Domain(DomainMixin):
    def __str__(self):
        return self.domain

class TenantUser(AbstractUser, BaseModel):
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='users')
    is_tenant_admin = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    
    class Meta:
        unique_together = ('username', 'tenant')
        verbose_name = 'Tenant User'
        verbose_name_plural = 'Tenant Users'
    
    def save(self, *args, **kwargs):
        if not self.pk and hasattr(self, 'tenant'):
            self.username = f"{self.username}@{self.tenant.id}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.username}@{self.tenant.name}"
```

#### **Tenant-Specific Models**
```python
# backend/tenants/models.py (continued)
class TenantRole(BaseModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    permissions = models.ManyToManyField('auth.Permission', blank=True)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='roles')
    
    class Meta:
        unique_together = ('name', 'tenant')
    
    def __str__(self):
        return f"{self.name}@{self.tenant.name}"

class TenantPermission(BaseModel):
    name = models.CharField(max_length=100)
    codename = models.CharField(max_length=100)
    content_type = models.ForeignKey('contenttypes.ContentType', on_delete=models.CASCADE)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='permissions')
    
    class Meta:
        unique_together = ('codename', 'content_type', 'tenant')
    
    def __str__(self):
        return f"{self.name}@{self.tenant.name}"
```

### **3. Tenant Middleware**

#### **Custom Tenant Middleware**
```python
# backend/tenants/middleware.py
from django_tenants.middleware import TenantMainMiddleware
from django.conf import settings
from django.http import Http404
from .models import Client

class CustomTenantMiddleware(TenantMainMiddleware):
    def process_request(self, request):
        connection = request.get_host().split(':')[0].lower()
        tenant = self.get_tenant(connection)
        
        if not tenant:
            # Handle public schema (superadmin)
            if connection in ['localhost', '127.0.0.1', 'admin.localhost']:
                request.tenant = None
                return None
            else:
                raise Http404("Tenant not found")
        
        request.tenant = tenant
        settings.CURRENT_TENANT = tenant
        return super().process_request(request)
    
    def get_tenant(self, hostname):
        """Get tenant based on hostname."""
        try:
            # Remove port if present
            hostname = hostname.split(':')[0]
            
            # Handle subdomain format: tenant.example.com
            if '.' in hostname and not hostname.startswith('www.'):
                subdomain = hostname.split('.')[0]
                return Client.objects.get(schema_name=subdomain)
            
            # Handle custom domain format: tenant.example.com
            return Client.objects.get(domains__domain=hostname)
            
        except Client.DoesNotExist:
            return None
```

#### **Tenant Context Middleware**
```python
# backend/tenants/middleware.py (continued)
from django.utils.deprecation import MiddlewareMixin

class TenantContextMiddleware(MiddlewareMixin):
    def process_request(self, request):
        """Add tenant context to request."""
        if hasattr(request, 'tenant') and request.tenant:
            request.tenant_context = {
                'tenant_id': request.tenant.id,
                'tenant_name': request.tenant.name,
                'schema_name': request.tenant.schema_name,
            }
        else:
            request.tenant_context = None
    
    def process_response(self, request, response):
        """Add tenant headers to response."""
        if hasattr(request, 'tenant') and request.tenant:
            response['X-Tenant-ID'] = str(request.tenant.id)
            response['X-Tenant-Name'] = request.tenant.name
        return response
```

### **4. URL Configuration**

#### **Main URL Configuration**
```python
# backend/core/urls.py
from django.contrib import admin
from django.urls import path, include
from django_tenants import urls as tenant_urls

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/superadmin/', include('superadmin.urls')),
    path('api/health/', include('health.urls')),
]

# Tenant-specific URLs
urlpatterns += tenant_urls.patterns
```

#### **Tenant URL Configuration**
```python
# backend/tenants/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'users', views.TenantUserViewSet)
router.register(r'roles', views.TenantRoleViewSet)
router.register(r'permissions', views.TenantPermissionViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('auth/', include('rest_framework.urls')),
    path('api/', include('api.urls')),
]
```

### **5. Admin Configuration**

#### **Tenant Admin Configuration**
```python
# backend/tenants/admin.py
from django.contrib import admin
from django_tenants.admin import TenantAdminMixin
from .models import Client, Domain, TenantUser, TenantRole, TenantPermission

@admin.register(Client)
class ClientAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'schema_name', 'paid_until', 'on_trial', 'created_on')
    list_filter = ('on_trial', 'created_on')
    search_fields = ('name', 'schema_name')
    readonly_fields = ('created_on',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'schema_name')
        }),
        ('Subscription', {
            'fields': ('paid_until', 'on_trial')
        }),
        ('System', {
            'fields': ('created_on',),
            'classes': ('collapse',)
        }),
    )

@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ('domain', 'tenant', 'is_primary')
    list_filter = ('is_primary',)
    search_fields = ('domain', 'tenant__name')
    autocomplete_fields = ['tenant']

@admin.register(TenantUser)
class TenantUserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'tenant', 'is_tenant_admin', 'is_active')
    list_filter = ('is_tenant_admin', 'is_active', 'tenant', 'date_joined')
    search_fields = ('username', 'email', 'tenant__name')
    autocomplete_fields = ['tenant']
    
    fieldsets = (
        ('User Information', {
            'fields': ('username', 'email', 'first_name', 'last_name')
        }),
        ('Tenant Information', {
            'fields': ('tenant', 'is_tenant_admin')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'department'),
            'classes': ('collapse',)
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'classes': ('collapse',)
        }),
        ('Important Dates', {
            'fields': ('date_joined', 'last_login'),
            'classes': ('collapse',)
        }),
    )

@admin.register(TenantRole)
class TenantRoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'tenant', 'description')
    list_filter = ('tenant',)
    search_fields = ('name', 'tenant__name')
    autocomplete_fields = ['tenant', 'permissions']
    filter_horizontal = ('permissions',)

@admin.register(TenantPermission)
class TenantPermissionAdmin(admin.ModelAdmin):
    list_display = ('name', 'codename', 'content_type', 'tenant')
    list_filter = ('content_type', 'tenant')
    search_fields = ('name', 'codename', 'tenant__name')
    autocomplete_fields = ['content_type', 'tenant']
```

### **6. Management Commands**

#### **Create Tenant Command**
```python
# backend/tenants/management/commands/create_tenant.py
from django.core.management.base import BaseCommand
from django_tenants.utils import tenant_context
from tenants.models import Client, Domain
from django.contrib.auth import get_user_model

User = get_user_model()

class Command(BaseCommand):
    help = 'Create a new tenant with domain'

    def add_arguments(self, parser):
        parser.add_argument('name', type=str, help='Tenant name')
        parser.add_argument('domain', type=str, help='Domain name')
        parser.add_argument('--admin-email', type=str, help='Admin email')
        parser.add_argument('--admin-password', type=str, help='Admin password')

    def handle(self, *args, **options):
        name = options['name']
        domain = options['domain']
        admin_email = options.get('admin_email')
        admin_password = options.get('admin_password')

        # Create tenant
        tenant = Client.objects.create(
            name=name,
            schema_name=name.lower().replace(' ', '_'),
            paid_until='2024-12-31',
            on_trial=True
        )

        # Create domain
        domain_obj = Domain.objects.create(
            domain=domain,
            tenant=tenant,
            is_primary=True
        )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created tenant "{name}" with domain "{domain}"')
        )

        # Create admin user if credentials provided
        if admin_email and admin_password:
            with tenant_context(tenant):
                admin_user = User.objects.create_user(
                    username=f'admin@{tenant.id}',
                    email=admin_email,
                    password=admin_password,
                    is_staff=True,
                    is_superuser=True,
                    is_tenant_admin=True,
                    tenant=tenant
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Created admin user: {admin_user.username}')
                )
```

#### **List Tenants Command**
```python
# backend/tenants/management/commands/list_tenants.py
from django.core.management.base import BaseCommand
from tenants.models import Client

class Command(BaseCommand):
    help = 'List all tenants'

    def handle(self, *args, **options):
        tenants = Client.objects.all()
        
        if not tenants:
            self.stdout.write(self.style.WARNING('No tenants found'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'Found {tenants.count()} tenants:'))
        
        for tenant in tenants:
            domains = tenant.domains.all()
            domain_list = ', '.join([d.domain for d in domains])
            
            self.stdout.write(
                f'  - {tenant.name} (schema: {tenant.schema_name})'
                f' - Domains: {domain_list}'
                f' - Trial: {"Yes" if tenant.on_trial else "No"}'
                f' - Paid until: {tenant.paid_until}'
            )
```

### **7. Database Migrations**

#### **Initial Tenant Migrations**
```python
# backend/tenants/migrations/0001_initial.py
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone

class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]

    operations = [
        migrations.CreateModel(
            name='Client',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('paid_until', models.DateField()),
                ('on_trial', models.BooleanField(default=True)),
                ('created_on', models.DateField(auto_now_add=True)),
                ('schema_name', models.CharField(max_length=63, unique=True)),
            ],
        ),
        migrations.CreateModel(
            name='Domain',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('domain', models.CharField(max_length=253, unique=True)),
                ('is_primary', models.BooleanField(default=True)),
                ('tenant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='domains', to='tenants.client')),
            ],
        ),
        migrations.CreateModel(
            name='TenantUser',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
                ('username', models.CharField(max_length=150, unique=True)),
                ('first_name', models.CharField(blank=True, max_length=150)),
                ('last_name', models.CharField(blank=True, max_length=150)),
                ('email', models.EmailField(blank=True, max_length=254)),
                ('is_staff', models.BooleanField(default=False)),
                ('is_active', models.BooleanField(default=True)),
                ('date_joined', models.DateTimeField(default=django.utils.timezone.now)),
                ('is_tenant_admin', models.BooleanField(default=False)),
                ('phone_number', models.CharField(blank=True, max_length=20, null=True)),
                ('department', models.CharField(blank=True, max_length=100, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.group', verbose_name='groups')),
                ('tenant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='users', to='tenants.client')),
                ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.permission', verbose_name='user permissions')),
            ],
            options={
                'verbose_name': 'Tenant User',
                'verbose_name_plural': 'Tenant Users',
            },
        ),
        migrations.AlterUniqueTogether(
            name='tenantuser',
            unique_together={('username', 'tenant')},
        ),
    ]
```

This focused file provides all essential multi-tenancy setup for Phase 2 while maintaining compliance with our coding standards and documentation guidelines. 