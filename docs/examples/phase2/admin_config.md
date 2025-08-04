# Phase 2: Admin Configuration
## Essential Admin Interface Configuration for Multi-Tenancy

### Overview

This document provides essential admin interface configuration examples for Phase 2, optimized for AI context limits.

**📚 Related Documentation:**
- `multi_tenancy_setup.md` - Multi-tenancy configuration
- `tenant_models.md` - Tenant model definitions
- `middleware_routing.md` - Middleware and routing
- `validation.md` - Validation scripts

### **1. Tenant Admin Configuration**

#### **Client Admin Configuration**
```python
# backend/tenants/admin.py
from django.contrib import admin
from django_tenants.admin import TenantAdminMixin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import Client, Domain, TenantUser, TenantRole, TenantPermission, TenantSettings

@admin.register(Client)
class ClientAdmin(TenantAdminMixin, admin.ModelAdmin):
    """
    Admin interface for Client (Tenant) model.
    """
    list_display = (
        'name', 
        'schema_name', 
        'paid_until', 
        'on_trial', 
        'created_on',
        'user_count',
        'status_display'
    )
    list_filter = ('on_trial', 'created_on', 'paid_until')
    search_fields = ('name', 'schema_name')
    readonly_fields = ('created_on', 'user_count', 'domain_list')
    ordering = ('-created_on',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'schema_name')
        }),
        ('Subscription', {
            'fields': ('paid_until', 'on_trial')
        }),
        ('Statistics', {
            'fields': ('user_count', 'domain_list'),
            'classes': ('collapse',)
        }),
        ('System', {
            'fields': ('created_on',),
            'classes': ('collapse',)
        }),
    )
    
    def user_count(self, obj):
        """Get user count for this tenant."""
        return obj.users.count()
    user_count.short_description = 'Users'
    
    def domain_list(self, obj):
        """Get list of domains for this tenant."""
        domains = obj.domains.all()
        if domains:
            return ', '.join([d.domain for d in domains])
        return 'No domains'
    domain_list.short_description = 'Domains'
    
    def status_display(self, obj):
        """Display tenant status with color coding."""
        if obj.is_active:
            return format_html(
                '<span style="color: green;">✓ Active</span>'
            )
        else:
            return format_html(
                '<span style="color: red;">✗ Expired</span>'
            )
    status_display.short_description = 'Status'
    
    def get_queryset(self, request):
        """Get queryset with related data."""
        return super().get_queryset(request).prefetch_related('users', 'domains')
    
    def get_readonly_fields(self, request, obj=None):
        """Make schema_name readonly after creation."""
        if obj:  # Editing existing object
            return self.readonly_fields + ('schema_name',)
        return self.readonly_fields
```

#### **Domain Admin Configuration**
```python
# backend/tenants/admin.py (continued)
@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    """
    Admin interface for Domain model.
    """
    list_display = ('domain', 'tenant', 'is_primary', 'full_url')
    list_filter = ('is_primary', 'tenant')
    search_fields = ('domain', 'tenant__name')
    autocomplete_fields = ['tenant']
    ordering = ('tenant__name', 'domain')
    
    fieldsets = (
        ('Domain Information', {
            'fields': ('domain', 'tenant')
        }),
        ('Configuration', {
            'fields': ('is_primary',)
        }),
    )
    
    def full_url(self, obj):
        """Display full URL for the domain."""
        return format_html(
            '<a href="{}" target="_blank">{}</a>',
            obj.get_full_url(),
            obj.get_full_url()
        )
    full_url.short_description = 'Full URL'
    
    def get_queryset(self, request):
        """Get queryset with related tenant data."""
        return super().get_queryset(request).select_related('tenant')
```

#### **Tenant User Admin Configuration**
```python
# backend/tenants/admin.py (continued)
@admin.register(TenantUser)
class TenantUserAdmin(admin.ModelAdmin):
    """
    Admin interface for TenantUser model.
    """
    list_display = (
        'username', 
        'email', 
        'tenant', 
        'is_tenant_admin', 
        'is_active',
        'full_name_display',
        'last_login_display'
    )
    list_filter = (
        'is_tenant_admin', 
        'is_active', 
        'tenant', 
        'date_joined',
        'is_staff',
        'is_superuser'
    )
    search_fields = ('username', 'email', 'first_name', 'last_name', 'tenant__name')
    autocomplete_fields = ['tenant', 'groups']
    readonly_fields = ('date_joined', 'last_login', 'password_display')
    ordering = ('-date_joined',)
    
    fieldsets = (
        ('User Information', {
            'fields': ('username', 'email', 'first_name', 'last_name')
        }),
        ('Tenant Information', {
            'fields': ('tenant', 'is_tenant_admin')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'department', 'employee_id', 'job_title'),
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
        ('Security', {
            'fields': ('password_display',),
            'classes': ('collapse',)
        }),
    )
    
    def full_name_display(self, obj):
        """Display full name or username."""
        return obj.full_name or obj.username
    full_name_display.short_description = 'Full Name'
    
    def last_login_display(self, obj):
        """Display last login with formatting."""
        if obj.last_login:
            return obj.last_login.strftime('%Y-%m-%d %H:%M')
        return 'Never'
    last_login_display.short_description = 'Last Login'
    
    def password_display(self, obj):
        """Display password status."""
        if obj.password:
            return 'Password set'
        return 'No password'
    password_display.short_description = 'Password'
    
    def get_queryset(self, request):
        """Get queryset with related data."""
        return super().get_queryset(request).select_related('tenant')
    
    def get_readonly_fields(self, request, obj=None):
        """Make username readonly after creation."""
        if obj:  # Editing existing object
            return self.readonly_fields + ('username',)
        return self.readonly_fields
```

### **2. Role and Permission Admin**

#### **Tenant Role Admin Configuration**
```python
# backend/tenants/admin.py (continued)
@admin.register(TenantRole)
class TenantRoleAdmin(admin.ModelAdmin):
    """
    Admin interface for TenantRole model.
    """
    list_display = ('name', 'tenant', 'description', 'is_default', 'is_system', 'permission_count')
    list_filter = ('tenant', 'is_default', 'is_system')
    search_fields = ('name', 'tenant__name', 'description')
    autocomplete_fields = ['tenant', 'permissions']
    filter_horizontal = ('permissions',)
    ordering = ('tenant__name', 'name')
    
    fieldsets = (
        ('Role Information', {
            'fields': ('name', 'tenant', 'description')
        }),
        ('Configuration', {
            'fields': ('is_default', 'is_system')
        }),
        ('Permissions', {
            'fields': ('permissions',),
            'description': 'Select permissions for this role'
        }),
    )
    
    def permission_count(self, obj):
        """Display permission count."""
        return obj.permissions.count()
    permission_count.short_description = 'Permissions'
    
    def get_queryset(self, request):
        """Get queryset with related data."""
        return super().get_queryset(request).select_related('tenant')
    
    def get_readonly_fields(self, request, obj=None):
        """Make system roles readonly."""
        if obj and obj.is_system:
            return self.readonly_fields + ('name', 'is_system')
        return self.readonly_fields
```

#### **Tenant Permission Admin Configuration**
```python
# backend/tenants/admin.py (continued)
@admin.register(TenantPermission)
class TenantPermissionAdmin(admin.ModelAdmin):
    """
    Admin interface for TenantPermission model.
    """
    list_display = ('name', 'codename', 'content_type', 'tenant', 'full_codename_display')
    list_filter = ('content_type', 'tenant')
    search_fields = ('name', 'codename', 'tenant__name', 'content_type__app_label')
    autocomplete_fields = ['content_type', 'tenant']
    ordering = ('content_type__app_label', 'codename')
    
    fieldsets = (
        ('Permission Information', {
            'fields': ('name', 'codename', 'content_type', 'tenant')
        }),
    )
    
    def full_codename_display(self, obj):
        """Display full permission codename."""
        return obj.full_codename
    full_codename_display.short_description = 'Full Codename'
    
    def get_queryset(self, request):
        """Get queryset with related data."""
        return super().get_queryset(request).select_related('content_type', 'tenant')
```

### **3. Tenant Settings Admin**

#### **Tenant Settings Admin Configuration**
```python
# backend/tenants/admin.py (continued)
@admin.register(TenantSettings)
class TenantSettingsAdmin(admin.ModelAdmin):
    """
    Admin interface for TenantSettings model.
    """
    list_display = ('tenant', 'company_name', 'enable_two_factor', 'enable_api_access', 'max_users')
    list_filter = ('enable_two_factor', 'enable_api_access', 'email_notifications', 'sms_notifications')
    search_fields = ('tenant__name', 'company_name')
    autocomplete_fields = ['tenant']
    ordering = ('tenant__name',)
    
    fieldsets = (
        ('Tenant', {
            'fields': ('tenant',)
        }),
        ('Branding', {
            'fields': ('company_name', 'logo_url', 'primary_color', 'secondary_color')
        }),
        ('Features', {
            'fields': ('enable_two_factor', 'enable_api_access', 'max_users', 'max_storage_gb')
        }),
        ('Notifications', {
            'fields': ('email_notifications', 'sms_notifications')
        }),
    )
    
    def get_queryset(self, request):
        """Get queryset with related tenant data."""
        return super().get_queryset(request).select_related('tenant')
```

### **4. Custom Admin Actions**

#### **Tenant Admin Actions**
```python
# backend/tenants/admin_actions.py
from django.contrib import admin
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .models import Client, TenantUser

@admin.register(Client)
class ClientAdminWithActions(ClientAdmin):
    """
    Enhanced Client admin with custom actions.
    """
    
    actions = [
        'extend_trial',
        'activate_tenant',
        'deactivate_tenant',
        'create_demo_data',
        'reset_tenant_data'
    ]
    
    def extend_trial(self, request, queryset):
        """Extend trial period for selected tenants."""
        updated = queryset.update(
            paid_until=timezone.now().date() + timedelta(days=30),
            on_trial=True
        )
        self.message_user(
            request,
            f'Successfully extended trial for {updated} tenant(s).'
        )
    extend_trial.short_description = "Extend trial by 30 days"
    
    def activate_tenant(self, request, queryset):
        """Activate selected tenants."""
        updated = queryset.update(on_trial=False)
        self.message_user(
            request,
            f'Successfully activated {updated} tenant(s).'
        )
    activate_tenant.short_description = "Activate tenants"
    
    def deactivate_tenant(self, request, queryset):
        """Deactivate selected tenants."""
        updated = queryset.update(
            paid_until=timezone.now().date() - timedelta(days=1)
        )
        self.message_user(
            request,
            f'Successfully deactivated {updated} tenant(s).'
        )
    deactivate_tenant.short_description = "Deactivate tenants"
    
    def create_demo_data(self, request, queryset):
        """Create demo data for selected tenants."""
        for tenant in queryset:
            # Create demo users
            TenantUser.objects.create(
                username=f'demo_user@{tenant.id}',
                email='demo@example.com',
                tenant=tenant,
                first_name='Demo',
                last_name='User',
                is_tenant_admin=True
            )
        self.message_user(
            request,
            f'Successfully created demo data for {queryset.count()} tenant(s).'
        )
    create_demo_data.short_description = "Create demo data"
    
    def reset_tenant_data(self, request, queryset):
        """Reset data for selected tenants (with confirmation)."""
        if request.POST.get('post') == 'yes':
            for tenant in queryset:
                # Delete all tenant users except superusers
                tenant.users.filter(is_superuser=False).delete()
            self.message_user(
                request,
                f'Successfully reset data for {queryset.count()} tenant(s).'
            )
        else:
            # Show confirmation
            return self.response_post_save_change(request, queryset.first())
    reset_tenant_data.short_description = "Reset tenant data"
```

### **5. Admin Site Configuration**

#### **Custom Admin Site**
```python
# backend/core/admin.py
from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils.html import format_html

class MultiTenantAdminSite(AdminSite):
    """
    Custom admin site for multi-tenant application.
    """
    site_header = "Multi-Tenant SaaS Administration"
    site_title = "SaaS Admin"
    index_title = "Welcome to Multi-Tenant SaaS Administration"
    
    def get_app_list(self, request):
        """
        Return a sorted list of all the installed apps that have been
        registered in this site.
        """
        app_list = super().get_app_list(request)
        
        # Add tenant context to admin
        if hasattr(request, 'tenant') and request.tenant:
            app_list.append({
                'name': 'Current Tenant',
                'app_label': 'tenant_info',
                'app_url': '',
                'has_module_perms': True,
                'models': [{
                    'name': request.tenant.name,
                    'object_name': 'tenant',
                    'admin_url': '',
                    'view_only': True,
                }],
            })
        
        return app_list
    
    def index(self, request, extra_context=None):
        """Custom index view with tenant information."""
        extra_context = extra_context or {}
        
        if hasattr(request, 'tenant') and request.tenant:
            extra_context['current_tenant'] = request.tenant
            extra_context['tenant_stats'] = {
                'users': request.tenant.users.count(),
                'domains': request.tenant.domains.count(),
                'days_remaining': request.tenant.days_remaining,
            }
        
        return super().index(request, extra_context)

# Create custom admin site instance
admin_site = MultiTenantAdminSite(name='multitenant_admin')

# Register models with custom admin site
admin_site.register(Client, ClientAdminWithActions)
admin_site.register(Domain, DomainAdmin)
admin_site.register(TenantUser, TenantUserAdmin)
admin_site.register(TenantRole, TenantRoleAdmin)
admin_site.register(TenantPermission, TenantPermissionAdmin)
admin_site.register(TenantSettings, TenantSettingsAdmin)
```

### **6. Admin Templates**

#### **Custom Admin Templates**
```html
<!-- backend/templates/admin/tenants/client/change_form.html -->
{% extends "admin/change_form.html" %}
{% load i18n admin_urls static admin_modify %}

{% block extrahead %}
{{ block.super }}
<style>
    .tenant-status {
        padding: 8px 12px;
        border-radius: 4px;
        font-weight: bold;
    }
    .tenant-status.active {
        background-color: #d4edda;
        color: #155724;
        border: 1px solid #c3e6cb;
    }
    .tenant-status.expired {
        background-color: #f8d7da;
        color: #721c24;
        border: 1px solid #f5c6cb;
    }
    .tenant-stats {
        background: #f8f9fa;
        padding: 15px;
        border-radius: 4px;
        margin-bottom: 20px;
    }
    .tenant-stats h3 {
        margin-top: 0;
        color: #495057;
    }
    .stat-item {
        display: inline-block;
        margin-right: 20px;
    }
    .stat-value {
        font-size: 18px;
        font-weight: bold;
        color: #007bff;
    }
</style>
{% endblock %}

{% block object-tools-items %}
    {% if original %}
        <li>
            <a href="{% url 'admin:tenants_client_users' original.pk %}" class="viewlink">
                View Users
            </a>
        </li>
        <li>
            <a href="{% url 'admin:tenants_client_domains' original.pk %}" class="viewlink">
                View Domains
            </a>
        </li>
    {% endif %}
    {{ block.super }}
{% endblock %}

{% block field_sets %}
    {% if original %}
        <div class="tenant-stats">
            <h3>Tenant Statistics</h3>
            <div class="stat-item">
                <span class="stat-value">{{ original.users.count }}</span>
                <br>Users
            </div>
            <div class="stat-item">
                <span class="stat-value">{{ original.domains.count }}</span>
                <br>Domains
            </div>
            <div class="stat-item">
                <span class="stat-value">{{ original.days_remaining }}</span>
                <br>Days Remaining
            </div>
        </div>
        
        <div class="tenant-status {% if original.is_active %}active{% else %}expired{% endif %}">
            Status: {% if original.is_active %}Active{% else %}Expired{% endif %}
        </div>
    {% endif %}
    
    {{ block.super }}
{% endblock %}
```

### **7. Admin Permissions**

#### **Admin Permission Configuration**
```python
# backend/tenants/admin_permissions.py
from django.contrib.auth.decorators import user_passes_test
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied

def tenant_admin_required(view_func):
    """
    Decorator to ensure user is a tenant admin.
    """
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('admin:login')
        
        if not request.user.is_tenant_admin and not request.user.is_superuser:
            raise PermissionDenied("Tenant admin access required")
        
        return view_func(request, *args, **kwargs)
    return wrapper

def superadmin_required(view_func):
    """
    Decorator to ensure user is a superadmin.
    """
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('admin:login')
        
        if not request.user.is_superuser:
            raise PermissionDenied("Superadmin access required")
        
        return view_func(request, *args, **kwargs)
    return wrapper

class TenantAdminMixin:
    """
    Mixin to add tenant-specific admin functionality.
    """
    
    def get_queryset(self, request):
        """Filter queryset based on tenant."""
        qs = super().get_queryset(request)
        
        if hasattr(request, 'tenant') and request.tenant:
            # Filter by tenant for non-superusers
            if not request.user.is_superuser:
                qs = qs.filter(tenant=request.tenant)
        
        return qs
    
    def save_model(self, request, obj, form, change):
        """Set tenant when saving model."""
        if hasattr(request, 'tenant') and request.tenant:
            if not change:  # Creating new object
                obj.tenant = request.tenant
        super().save_model(request, obj, form, change)
```

This focused file provides all essential admin configuration for Phase 2 while maintaining compliance with our coding standards and documentation guidelines. 