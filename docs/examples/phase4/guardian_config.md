# Phase 4: Django Guardian Configuration
## Complete Setup and Configuration Guide

### Overview
This document provides the complete setup and configuration for django-guardian integration in Phase 4 of the multi-tenant SaaS application.

### 1. Installation and Basic Configuration

#### Install django-guardian
```bash
# backend/requirements.txt
django-guardian==2.4.0
```

#### Basic Settings Configuration
```python
# backend/core/settings/base.py

# Add guardian to INSTALLED_APPS
INSTALLED_APPS += [
    'guardian',
]

# Configure authentication backends
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'guardian.backends.ObjectPermissionBackend',
]

# Guardian Configuration
ANONYMOUS_USER_NAME = None  # Disable anonymous user permissions

# Guardian settings for multi-tenant
GUARDIAN_RAISE_403 = True
GUARDIAN_RENDER_403 = True
GUARDIAN_TEMPLATE_403 = '403.html'
```

### 2. Multi-Tenant Guardian Configuration

#### Tenant-Aware Guardian Settings
```python
# backend/core/settings/tenant.py

# Guardian configuration for tenants
GUARDIAN_OBJECT_PERMISSIONS_ENABLED = True
GUARDIAN_GET_CONTENT_TYPE = 'guardian.shortcuts.get_content_type'

# Custom guardian backend for tenant isolation
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'tenants.backends.TenantObjectPermissionBackend',
]
```

#### Custom Tenant Guardian Backend
```python
# backend/tenants/backends.py
from guardian.backends import ObjectPermissionBackend
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

class TenantObjectPermissionBackend(ObjectPermissionBackend):
    """
    Custom guardian backend for tenant isolation.
    """
    
    def get_user_permissions(self, user, obj=None):
        """Get user permissions with tenant isolation."""
        if not user.is_authenticated:
            return Permission.objects.none()
        
        # Filter permissions by tenant
        if hasattr(user, 'tenant'):
            return Permission.objects.filter(
                content_type__app_label__in=self._get_tenant_apps(user.tenant)
            )
        
        return Permission.objects.none()
    
    def _get_tenant_apps(self, tenant):
        """Get apps available for tenant."""
        return ['tenants', 'app_main']  # Add more apps as needed
```

### 3. Permission Models Integration

#### Enhanced Tenant Models with Guardian
```python
# backend/tenants/models.py
from django.db import models
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from guardian.shortcuts import assign_perm, remove_perm, get_perms

class TenantRole(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    tenant = models.ForeignKey('Client', on_delete=models.CASCADE)
    permissions = models.ManyToManyField(Permission, blank=True)
    is_system_role = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('name', 'tenant')
        ordering = ['name']
    
    def assign_permission(self, permission_name, model):
        """Assign permission to role."""
        content_type = ContentType.objects.get_for_model(model)
        permission, created = Permission.objects.get_or_create(
            codename=permission_name,
            content_type=content_type,
            defaults={'name': permission_name.replace('_', ' ').title()}
        )
        self.permissions.add(permission)
        return permission
    
    def get_all_permissions(self):
        """Get all permissions including inherited ones."""
        permissions = set(self.permissions.all())
        
        # Add inherited permissions based on role hierarchy
        if self.name == 'admin':
            manager_permissions = TenantRole.objects.filter(
                name='manager', tenant=self.tenant
            ).first()
            if manager_permissions:
                permissions.update(manager_permissions.permissions.all())
        
        return permissions

class TenantUserRole(models.Model):
    user = models.ForeignKey('TenantUser', on_delete=models.CASCADE)
    role = models.ForeignKey(TenantRole, on_delete=models.CASCADE)
    assigned_by = models.ForeignKey(
        'TenantUser', 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='role_assignments'
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'role')
    
    def assign_object_permission(self, obj, permission_name):
        """Assign object-specific permission to user."""
        assign_perm(permission_name, self.user, obj)
    
    def remove_object_permission(self, obj, permission_name):
        """Remove object-specific permission from user."""
        remove_perm(permission_name, self.user, obj)
```

### 4. Permission Decorators and Mixins

#### Custom Permission Decorators
```python
# backend/tenants/decorators.py
from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from guardian.shortcuts import get_objects_for_user

def tenant_permission_required(permission_name, model_class=None):
    """
    Decorator to check tenant-specific permissions.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            # Check tenant membership
            if not hasattr(request.user, 'tenant'):
                raise PermissionDenied("User not associated with any tenant")
            
            # Check permission
            if model_class:
                # Object-level permission
                obj = kwargs.get('pk') or kwargs.get('id')
                if obj:
                    obj_instance = model_class.objects.get(pk=obj)
                    if not request.user.has_perm(permission_name, obj_instance):
                        raise PermissionDenied
                else:
                    # Model-level permission
                    if not request.user.has_perm(permission_name, model_class):
                        raise PermissionDenied
            else:
                # Global permission
                if not request.user.has_perm(permission_name):
                    raise PermissionDenied
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator

def tenant_object_permission_required(permission_name, model_class):
    """
    Decorator for object-level permissions.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            obj_id = kwargs.get('pk') or kwargs.get('id')
            if not obj_id:
                raise PermissionDenied("Object ID required")
            
            try:
                obj = model_class.objects.get(pk=obj_id)
                if not request.user.has_perm(permission_name, obj):
                    raise PermissionDenied
            except model_class.DoesNotExist:
                raise PermissionDenied("Object not found")
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator
```

#### Permission Mixins for Views
```python
# backend/tenants/mixins.py
from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import UserPassesTestMixin
from guardian.shortcuts import get_objects_for_user

class TenantPermissionMixin(UserPassesTestMixin):
    """
    Mixin for tenant-specific permission checking.
    """
    permission_required = None
    model_class = None
    
    def test_func(self):
        """Test if user has required permission."""
        if not self.request.user.is_authenticated:
            return False
        
        if not hasattr(self.request.user, 'tenant'):
            return False
        
        if not self.permission_required:
            return True
        
        if self.model_class:
            return self.request.user.has_perm(self.permission_required, self.model_class)
        else:
            return self.request.user.has_perm(self.permission_required)

class TenantObjectPermissionMixin(UserPassesTestMixin):
    """
    Mixin for object-level permission checking.
    """
    permission_required = None
    model_class = None
    
    def test_func(self):
        """Test if user has required object permission."""
        if not self.request.user.is_authenticated:
            return False
        
        if not self.permission_required or not self.model_class:
            return True
        
        obj_id = self.kwargs.get('pk') or self.kwargs.get('id')
        if not obj_id:
            return False
        
        try:
            obj = self.model_class.objects.get(pk=obj_id)
            return self.request.user.has_perm(self.permission_required, obj)
        except self.model_class.DoesNotExist:
            return False

class TenantQuerysetMixin:
    """
    Mixin to filter queryset by user permissions.
    """
    permission_required = None
    model_class = None
    
    def get_queryset(self):
        """Filter queryset by user permissions."""
        if not self.permission_required or not self.model_class:
            return super().get_queryset()
        
        return get_objects_for_user(
            self.request.user,
            self.permission_required,
            self.model_class
        )
```

### 5. Guardian Integration with DRF

#### DRF Permission Classes
```python
# backend/tenants/permissions.py
from rest_framework import permissions
from guardian.shortcuts import get_objects_for_user

class TenantObjectPermission(permissions.BasePermission):
    """
    Custom permission class for tenant object permissions.
    """
    perms_map = {
        'GET': ['%(app_label)s.view_%(model_name)s'],
        'OPTIONS': ['%(app_label)s.view_%(model_name)s'],
        'HEAD': ['%(app_label)s.view_%(model_name)s'],
        'POST': ['%(app_label)s.add_%(model_name)s'],
        'PUT': ['%(app_label)s.change_%(model_name)s'],
        'PATCH': ['%(app_label)s.change_%(model_name)s'],
        'DELETE': ['%(app_label)s.delete_%(model_name)s'],
    }
    
    def get_required_permissions(self, method, model_cls):
        """Get required permissions for method."""
        app_label = model_cls._meta.app_label
        model_name = model_cls._meta.model_name
        
        return [perm % {
            'app_label': app_label,
            'model_name': model_name,
        } for perm in self.perms_map[method]]
    
    def has_permission(self, request, view):
        """Check if user has permission for the view."""
        if not request.user.is_authenticated:
            return False
        
        if not hasattr(request.user, 'tenant'):
            return False
        
        model_cls = getattr(view, 'model', None)
        if not model_cls:
            return True
        
        perms = self.get_required_permissions(request.method, model_cls)
        return all(request.user.has_perm(perm, model_cls) for perm in perms)
    
    def has_object_permission(self, request, view, obj):
        """Check if user has permission for the object."""
        if not request.user.is_authenticated:
            return False
        
        model_cls = obj.__class__
        perms = self.get_required_permissions(request.method, model_cls)
        return all(request.user.has_perm(perm, obj) for perm in perms)

class TenantQuerysetPermission(permissions.BasePermission):
    """
    Permission class that filters queryset by user permissions.
    """
    def get_queryset(self, request, view):
        """Filter queryset by user permissions."""
        model_cls = getattr(view, 'model', None)
        if not model_cls:
            return view.get_queryset()
        
        perms = ['%(app_label)s.view_%(model_name)s' % {
            'app_label': model_cls._meta.app_label,
            'model_name': model_cls._meta.model_name,
        }]
        
        return get_objects_for_user(request.user, perms, model_cls)
```

### 6. Guardian Configuration Validation

#### Configuration Test
```python
# backend/testing/tests/test_guardian_config.py
from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from guardian.shortcuts import assign_perm, get_perms
from tenants.models import TenantUser, TenantRole, Client

class GuardianConfigTests(TestCase):
    def setUp(self):
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.user = TenantUser.objects.create(
            username='testuser',
            email='test@example.com',
            tenant=self.tenant
        )
        self.role = TenantRole.objects.create(
            name='Test Role',
            tenant=self.tenant
        )
    
    def test_guardian_backend_configured(self):
        """Test that guardian backend is properly configured."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        # Test that guardian backend is in AUTHENTICATION_BACKENDS
        from django.conf import settings
        self.assertIn('guardian.backends.ObjectPermissionBackend', 
                     settings.AUTHENTICATION_BACKENDS)
    
    def test_object_permission_assignment(self):
        """Test object permission assignment."""
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        
        # Assign permission to user
        assign_perm(permission, self.user, self.user)
        
        # Check permission
        perms = get_perms(self.user, self.user)
        self.assertIn('view_tenantuser', perms)
    
    def test_tenant_isolation(self):
        """Test that permissions are isolated by tenant."""
        other_tenant = Client.objects.create(
            name='Other Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        other_user = TenantUser.objects.create(
            username='otheruser',
            email='other@example.com',
            tenant=other_tenant
        )
        
        # Assign permission to user in first tenant
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        assign_perm(permission, self.user, self.user)
        
        # Other user should not have permission
        perms = get_perms(other_user, self.user)
        self.assertNotIn('view_tenantuser', perms)
```

### 7. Guardian Performance Optimization

#### Permission Caching
```python
# backend/core/settings/base.py

# Cache configuration for guardian permissions
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    },
    'guardian': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/2',
        'TIMEOUT': 300,  # 5 minutes
    }
}

# Guardian cache settings
GUARDIAN_CACHE_TIMEOUT = 300
GUARDIAN_CACHE_PREFIX = 'guardian'
```

#### Custom Guardian Cache Backend
```python
# backend/tenants/cache.py
from django.core.cache import cache
from guardian.core import ObjectPermissionChecker

class TenantObjectPermissionChecker(ObjectPermissionChecker):
    """
    Custom permission checker with tenant-aware caching.
    """
    
    def get_cache_key(self, obj, permission):
        """Generate cache key with tenant information."""
        if hasattr(self.user, 'tenant'):
            tenant_id = self.user.tenant.id
        else:
            tenant_id = 'no_tenant'
        
        return f"guardian:{tenant_id}:{self.user.id}:{obj._meta.model_name}:{obj.id}:{permission}"
    
    def get_perms(self, obj):
        """Get permissions with caching."""
        cache_key = f"guardian_perms:{self.user.id}:{obj._meta.model_name}:{obj.id}"
        cached_perms = cache.get(cache_key)
        
        if cached_perms is None:
            cached_perms = super().get_perms(obj)
            cache.set(cache_key, cached_perms, 300)  # 5 minutes
        
        return cached_perms
```

### 8. Guardian Security Configuration

#### Security Settings
```python
# backend/core/settings/base.py

# Guardian security settings
GUARDIAN_RAISE_403 = True
GUARDIAN_RENDER_403 = True
GUARDIAN_TEMPLATE_403 = '403.html'

# Disable anonymous permissions
ANONYMOUS_USER_NAME = None

# Guardian object permissions enabled
GUARDIAN_OBJECT_PERMISSIONS_ENABLED = True

# Guardian get content type function
GUARDIAN_GET_CONTENT_TYPE = 'guardian.shortcuts.get_content_type'
```

### 9. Guardian Integration Checklist

#### Configuration Checklist
- [ ] django-guardian installed and configured
- [ ] Guardian authentication backends configured
- [ ] Guardian settings properly set
- [ ] Custom tenant guardian backend created
- [ ] Permission models integrated with guardian
- [ ] Permission decorators and mixins created
- [ ] DRF permission classes implemented
- [ ] Guardian caching configured
- [ ] Guardian security settings applied
- [ ] Guardian tests written and passing

#### Performance Checklist
- [ ] Permission caching working
- [ ] Cache invalidation implemented
- [ ] Performance tests passing
- [ ] Memory usage acceptable
- [ ] Cache hit rates monitored

#### Security Checklist
- [ ] Tenant isolation working
- [ ] Object permissions working
- [ ] Permission inheritance working
- [ ] Security tests passing
- [ ] No permission bypasses

### 10. Next Steps

After completing Guardian configuration:
1. Implement permission service layer
2. Create role management interface
3. Set up permission inheritance
4. Implement audit logging
5. Configure permission caching
6. Write comprehensive tests

### References
- [Django Guardian Documentation](https://django-guardian.readthedocs.io/)
- [Guardian Object Permissions](https://django-guardian.readthedocs.io/en/stable/userguide/check.html)
- [Guardian Caching](https://django-guardian.readthedocs.io/en/stable/userguide/performance.html) 