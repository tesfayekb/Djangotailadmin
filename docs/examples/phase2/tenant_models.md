# Phase 2: Tenant Models
## Essential Tenant Model Definitions for Multi-Tenancy

### Overview

This document provides essential tenant model definitions for Phase 2, optimized for AI context limits.

**📚 Related Documentation:**
- `multi_tenancy_setup.md` - Multi-tenancy configuration
- `middleware_routing.md` - Middleware and routing
- `admin_config.md` - Admin interface configuration
- `validation.md` - Validation scripts
- `CODING_STANDARDS_PATTERNS.md` - Model standards

### **1. Core Tenant Models**

#### **Client Model (Tenant)**
```python
# backend/tenants/models.py
from django.db import models
from django_tenants.models import TenantMixin
from core.models import BaseModel

class Client(TenantMixin):
    """
    Tenant model that represents a client/organization.
    Each client gets their own database schema.
    """
    name = models.CharField(max_length=100, help_text="Organization name")
    schema_name = models.CharField(max_length=63, unique=True, help_text="Database schema name")
    paid_until = models.DateField(help_text="Subscription end date")
    on_trial = models.BooleanField(default=True, help_text="Is the tenant on trial?")
    created_on = models.DateField(auto_now_add=True, help_text="Tenant creation date")
    
    # Tenant settings
    auto_create_schema = True
    auto_drop_schema = True
    
    class Meta:
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'
        ordering = ['-created_on']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        """Auto-generate schema_name if not provided."""
        if not self.schema_name:
            self.schema_name = self.name.lower().replace(' ', '_').replace('-', '_')
        super().save(*args, **kwargs)
    
    @property
    def is_active(self):
        """Check if tenant subscription is active."""
        from django.utils import timezone
        return self.paid_until >= timezone.now().date()
    
    @property
    def days_remaining(self):
        """Get days remaining in subscription."""
        from django.utils import timezone
        delta = self.paid_until - timezone.now().date()
        return delta.days
```

#### **Domain Model**
```python
# backend/tenants/models.py (continued)
from django_tenants.models import DomainMixin

class Domain(DomainMixin):
    """
    Domain model for tenant URL routing.
    Each tenant can have multiple domains.
    """
    
    class Meta:
        verbose_name = 'Domain'
        verbose_name_plural = 'Domains'
    
    def __str__(self):
        return self.domain
    
    @property
    def is_primary_domain(self):
        """Check if this is the primary domain for the tenant."""
        return self.is_primary
    
    def get_full_url(self, path=''):
        """Get full URL for this domain."""
        protocol = 'https' if self.domain.startswith('https') else 'http'
        return f"{protocol}://{self.domain}{path}"
```

### **2. User Models**

#### **Tenant User Model**
```python
# backend/tenants/models.py (continued)
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator

class TenantUser(AbstractUser, BaseModel):
    """
    Custom user model for tenant-specific users.
    Each user belongs to a specific tenant.
    """
    tenant = models.ForeignKey(
        Client, 
        on_delete=models.CASCADE, 
        related_name='users',
        help_text="Tenant this user belongs to"
    )
    is_tenant_admin = models.BooleanField(
        default=False,
        help_text="Is this user a tenant administrator?"
    )
    
    # Contact information
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )
    phone_number = models.CharField(
        validators=[phone_regex], 
        max_length=17, 
        blank=True, 
        null=True,
        help_text="Phone number"
    )
    department = models.CharField(
        max_length=100, 
        blank=True, 
        null=True,
        help_text="User's department"
    )
    
    # Additional fields
    employee_id = models.CharField(
        max_length=50, 
        blank=True, 
        null=True,
        help_text="Employee ID"
    )
    job_title = models.CharField(
        max_length=100, 
        blank=True, 
        null=True,
        help_text="Job title"
    )
    
    class Meta:
        unique_together = ('username', 'tenant')
        verbose_name = 'Tenant User'
        verbose_name_plural = 'Tenant Users'
        ordering = ['-date_joined']
    
    def __str__(self):
        return f"{self.username}@{self.tenant.name}"
    
    def save(self, *args, **kwargs):
        """Auto-generate username with tenant prefix if not provided."""
        if not self.pk and hasattr(self, 'tenant'):
            if not self.username.endswith(f"@{self.tenant.id}"):
                self.username = f"{self.username}@{self.tenant.id}"
        super().save(*args, **kwargs)
    
    @property
    def full_name(self):
        """Get user's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username
    
    @property
    def display_name(self):
        """Get display name for UI."""
        return self.full_name or self.username
    
    def has_tenant_permission(self, permission):
        """Check if user has specific permission in their tenant."""
        return self.has_perm(permission)
    
    def is_tenant_superuser(self):
        """Check if user is superuser within their tenant."""
        return self.is_tenant_admin or self.is_superuser
```

### **3. Role and Permission Models**

#### **Tenant Role Model**
```python
# backend/tenants/models.py (continued)
class TenantRole(BaseModel):
    """
    Role model for tenant-specific roles.
    Each role belongs to a specific tenant.
    """
    name = models.CharField(max_length=100, help_text="Role name")
    description = models.TextField(blank=True, help_text="Role description")
    permissions = models.ManyToManyField(
        'auth.Permission', 
        blank=True,
        help_text="Permissions for this role"
    )
    tenant = models.ForeignKey(
        Client, 
        on_delete=models.CASCADE, 
        related_name='roles',
        help_text="Tenant this role belongs to"
    )
    
    # Role settings
    is_default = models.BooleanField(
        default=False,
        help_text="Is this the default role for new users?"
    )
    is_system = models.BooleanField(
        default=False,
        help_text="Is this a system role that cannot be deleted?"
    )
    
    class Meta:
        unique_together = ('name', 'tenant')
        verbose_name = 'Tenant Role'
        verbose_name_plural = 'Tenant Roles'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name}@{self.tenant.name}"
    
    def get_permission_names(self):
        """Get list of permission names for this role."""
        return [f"{perm.content_type.app_label}.{perm.codename}" 
                for perm in self.permissions.all()]
    
    def has_permission(self, permission_name):
        """Check if role has specific permission."""
        app_label, codename = permission_name.split('.')
        return self.permissions.filter(
            content_type__app_label=app_label,
            codename=codename
        ).exists()
```

#### **Tenant Permission Model**
```python
# backend/tenants/models.py (continued)
class TenantPermission(BaseModel):
    """
    Custom permission model for tenant-specific permissions.
    """
    name = models.CharField(max_length=100, help_text="Permission name")
    codename = models.CharField(max_length=100, help_text="Permission codename")
    content_type = models.ForeignKey(
        'contenttypes.ContentType', 
        on_delete=models.CASCADE,
        help_text="Content type for this permission"
    )
    tenant = models.ForeignKey(
        Client, 
        on_delete=models.CASCADE, 
        related_name='permissions',
        help_text="Tenant this permission belongs to"
    )
    
    class Meta:
        unique_together = ('codename', 'content_type', 'tenant')
        verbose_name = 'Tenant Permission'
        verbose_name_plural = 'Tenant Permissions'
        ordering = ['content_type__app_label', 'codename']
    
    def __str__(self):
        return f"{self.name}@{self.tenant.name}"
    
    @property
    def full_codename(self):
        """Get full permission codename."""
        return f"{self.content_type.app_label}.{self.codename}"
```

### **4. Tenant Settings Model**

#### **Tenant Settings Model**
```python
# backend/tenants/models.py (continued)
class TenantSettings(BaseModel):
    """
    Settings model for tenant-specific configurations.
    """
    tenant = models.OneToOneField(
        Client, 
        on_delete=models.CASCADE, 
        related_name='settings',
        help_text="Tenant these settings belong to"
    )
    
    # Branding settings
    company_name = models.CharField(
        max_length=100, 
        blank=True,
        help_text="Company name for branding"
    )
    logo_url = models.URLField(
        blank=True,
        help_text="URL to company logo"
    )
    primary_color = models.CharField(
        max_length=7, 
        default='#3B82F6',
        help_text="Primary brand color (hex)"
    )
    secondary_color = models.CharField(
        max_length=7, 
        default='#6B7280',
        help_text="Secondary brand color (hex)"
    )
    
    # Feature settings
    enable_two_factor = models.BooleanField(
        default=True,
        help_text="Enable two-factor authentication"
    )
    enable_api_access = models.BooleanField(
        default=True,
        help_text="Enable API access for this tenant"
    )
    max_users = models.PositiveIntegerField(
        default=100,
        help_text="Maximum number of users allowed"
    )
    max_storage_gb = models.PositiveIntegerField(
        default=10,
        help_text="Maximum storage in GB"
    )
    
    # Notification settings
    email_notifications = models.BooleanField(
        default=True,
        help_text="Enable email notifications"
    )
    sms_notifications = models.BooleanField(
        default=False,
        help_text="Enable SMS notifications"
    )
    
    class Meta:
        verbose_name = 'Tenant Settings'
        verbose_name_plural = 'Tenant Settings'
    
    def __str__(self):
        return f"Settings for {self.tenant.name}"
    
    def save(self, *args, **kwargs):
        """Auto-set company name if not provided."""
        if not self.company_name:
            self.company_name = self.tenant.name
        super().save(*args, **kwargs)
```

### **5. Model Managers**

#### **Tenant User Manager**
```python
# backend/tenants/managers.py
from django.contrib.auth.models import BaseUserManager
from django.db import models

class TenantUserManager(BaseUserManager):
    """
    Custom manager for TenantUser model.
    """
    
    def create_user(self, username, email=None, password=None, **extra_fields):
        """Create a regular user."""
        if not username:
            raise ValueError('Username is required')
        
        email = self.normalize_email(email) if email else None
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        """Create a superuser."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_tenant_admin', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(username, email, password, **extra_fields)
    
    def get_by_natural_key(self, username):
        """Get user by natural key (username)."""
        return self.get(username=username)
```

#### **Tenant Role Manager**
```python
# backend/tenants/managers.py (continued)
class TenantRoleManager(models.Manager):
    """
    Custom manager for TenantRole model.
    """
    
    def get_default_role(self, tenant):
        """Get default role for a tenant."""
        return self.filter(tenant=tenant, is_default=True).first()
    
    def get_system_roles(self, tenant):
        """Get system roles for a tenant."""
        return self.filter(tenant=tenant, is_system=True)
    
    def create_default_roles(self, tenant):
        """Create default roles for a new tenant."""
        roles_data = [
            {
                'name': 'Admin',
                'description': 'Full access to all features',
                'is_default': False,
                'is_system': True,
            },
            {
                'name': 'Manager',
                'description': 'Manage users and content',
                'is_default': False,
                'is_system': False,
            },
            {
                'name': 'User',
                'description': 'Standard user access',
                'is_default': True,
                'is_system': False,
            },
        ]
        
        for role_data in roles_data:
            self.create(tenant=tenant, **role_data)
```

### **6. Model Signals**

#### **Tenant User Signals**
```python
# backend/tenants/signals.py
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import Client, TenantSettings, TenantRole

User = get_user_model()

@receiver(post_save, sender=Client)
def create_tenant_settings(sender, instance, created, **kwargs):
    """Create tenant settings when a new tenant is created."""
    if created:
        TenantSettings.objects.create(tenant=instance)

@receiver(post_save, sender=Client)
def create_default_roles(sender, instance, created, **kwargs):
    """Create default roles when a new tenant is created."""
    if created:
        TenantRole.objects.create_default_roles(instance)

@receiver(post_save, sender=User)
def assign_default_role(sender, instance, created, **kwargs):
    """Assign default role to new users."""
    if created and hasattr(instance, 'tenant'):
        default_role = TenantRole.objects.get_default_role(instance.tenant)
        if default_role:
            instance.groups.add(default_role)
```

### **7. Model Validators**

#### **Custom Validators**
```python
# backend/tenants/validators.py
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
import re

def validate_schema_name(value):
    """Validate schema name format."""
    if not re.match(r'^[a-z][a-z0-9_]*$', value):
        raise ValidationError(
            'Schema name must start with a letter and contain only lowercase letters, numbers, and underscores.'
        )
    
    if len(value) > 63:
        raise ValidationError('Schema name must be 63 characters or less.')
    
    # Reserved words
    reserved_words = ['public', 'information_schema', 'pg_catalog', 'pg_toast']
    if value.lower() in reserved_words:
        raise ValidationError(f'"{value}" is a reserved word and cannot be used as a schema name.')

def validate_domain_name(value):
    """Validate domain name format."""
    if not re.match(r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$', value):
        raise ValidationError('Invalid domain name format.')
    
    if len(value) > 253:
        raise ValidationError('Domain name must be 253 characters or less.')

def validate_phone_number(value):
    """Validate phone number format."""
    if value and not re.match(r'^\+?1?\d{9,15}$', value):
        raise ValidationError(
            'Phone number must be entered in the format: "+999999999". Up to 15 digits allowed.'
        )
```

This focused file provides all essential tenant model definitions for Phase 2 while maintaining compliance with our coding standards and documentation guidelines. 