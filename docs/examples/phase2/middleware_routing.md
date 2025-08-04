# Phase 2: Middleware and Routing
## Essential Middleware and Routing for Multi-Tenancy

### Overview

This document provides essential middleware and routing examples for Phase 2, optimized for AI context limits.

**📚 Related Documentation:**
- `multi_tenancy_setup.md` - Multi-tenancy configuration
- `tenant_models.md` - Tenant model definitions
- `admin_config.md` - Admin interface configuration
- `validation.md` - Validation scripts

### **1. Tenant Middleware**

#### **Custom Tenant Middleware**
```python
# backend/tenants/middleware.py
from django_tenants.middleware import TenantMainMiddleware
from django.conf import settings
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import redirect
from .models import Client

class CustomTenantMiddleware(TenantMainMiddleware):
    """
    Custom tenant middleware that handles tenant routing and access control.
    """
    
    def process_request(self, request):
        """Process request and set tenant context."""
        connection = request.get_host().split(':')[0].lower()
        tenant = self.get_tenant(connection)
        
        # Handle public schema (superadmin)
        if self.is_public_schema(connection):
            request.tenant = None
            request.tenant_context = None
            return None
        
        # Handle tenant-specific requests
        if not tenant:
            if settings.DEBUG:
                # In debug mode, show helpful error
                return HttpResponseForbidden(
                    f"Tenant not found for hostname: {connection}. "
                    "Available tenants: {', '.join([t.name for t in Client.objects.all()])}"
                )
            else:
                raise Http404("Tenant not found")
        
        # Set tenant context
        request.tenant = tenant
        request.tenant_context = {
            'tenant_id': tenant.id,
            'tenant_name': tenant.name,
            'schema_name': tenant.schema_name,
            'is_active': tenant.is_active,
        }
        
        # Check tenant subscription
        if not tenant.is_active:
            return HttpResponseForbidden("Tenant subscription has expired")
        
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
    
    def is_public_schema(self, hostname):
        """Check if this is a public schema request."""
        public_hosts = [
            'localhost',
            '127.0.0.1',
            'admin.localhost',
            'admin.127.0.0.1',
            'superadmin.localhost',
            'superadmin.127.0.0.1',
        ]
        return hostname in public_hosts
```

#### **Tenant Context Middleware**
```python
# backend/tenants/middleware.py (continued)
from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache

class TenantContextMiddleware(MiddlewareMixin):
    """
    Middleware to add tenant context to requests and responses.
    """
    
    def process_request(self, request):
        """Add tenant context to request."""
        if hasattr(request, 'tenant') and request.tenant:
            # Add tenant info to request
            request.tenant_context = {
                'tenant_id': request.tenant.id,
                'tenant_name': request.tenant.name,
                'schema_name': request.tenant.schema_name,
                'is_active': request.tenant.is_active,
                'days_remaining': request.tenant.days_remaining,
            }
            
            # Add tenant to cache key prefix
            cache.set('current_tenant', request.tenant.id, 300)
        else:
            request.tenant_context = None
            cache.set('current_tenant', None, 300)
    
    def process_response(self, request, response):
        """Add tenant headers to response."""
        if hasattr(request, 'tenant') and request.tenant:
            response['X-Tenant-ID'] = str(request.tenant.id)
            response['X-Tenant-Name'] = request.tenant.name
            response['X-Tenant-Schema'] = request.tenant.schema_name
            response['X-Tenant-Active'] = str(request.tenant.is_active).lower()
        return response
    
    def process_exception(self, request, exception):
        """Handle tenant-specific exceptions."""
        if hasattr(request, 'tenant') and request.tenant:
            # Log tenant-specific errors
            import logging
            logger = logging.getLogger('tenant')
            logger.error(f"Tenant {request.tenant.name} error: {exception}")
        return None
```

#### **Tenant Authentication Middleware**
```python
# backend/tenants/middleware.py (continued)
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

User = get_user_model()

class TenantAuthenticationMiddleware(MiddlewareMixin):
    """
    Middleware to handle tenant-specific authentication.
    """
    
    def process_request(self, request):
        """Process authentication for tenant context."""
        if hasattr(request, 'tenant') and request.tenant:
            # Ensure user belongs to the correct tenant
            if hasattr(request, 'user') and request.user.is_authenticated:
                if not self.user_belongs_to_tenant(request.user, request.tenant):
                    # User doesn't belong to this tenant
                    from django.contrib.auth import logout
                    logout(request)
                    return redirect('login')
        
        return None
    
    def user_belongs_to_tenant(self, user, tenant):
        """Check if user belongs to the specified tenant."""
        if user.is_superuser:
            return True  # Superusers can access all tenants
        
        return hasattr(user, 'tenant') and user.tenant == tenant
```

### **2. URL Routing**

#### **Main URL Configuration**
```python
# backend/core/urls.py
from django.contrib import admin
from django.urls import path, include
from django_tenants import urls as tenant_urls
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Superadmin URLs (public schema)
    path('admin/', admin.site.urls),
    path('api/superadmin/', include('superadmin.urls')),
    path('api/health/', include('health.urls')),
    
    # Static files
    *static(settings.STATIC_URL, document_root=settings.STATIC_ROOT),
    *static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT),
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

# API router for tenant endpoints
router = DefaultRouter()
router.register(r'users', views.TenantUserViewSet, basename='tenant-user')
router.register(r'roles', views.TenantRoleViewSet, basename='tenant-role')
router.register(r'permissions', views.TenantPermissionViewSet, basename='tenant-permission')
router.register(r'settings', views.TenantSettingsViewSet, basename='tenant-settings')

urlpatterns = [
    # API endpoints
    path('api/', include(router.urls)),
    
    # Authentication endpoints
    path('api/auth/', include('rest_framework.urls')),
    path('api/auth/', include('djoser.urls')),
    path('api/auth/', include('djoser.urls.jwt')),
    
    # Tenant-specific endpoints
    path('api/dashboard/', include('dashboard.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/notifications/', include('notifications.urls')),
    
    # Webhook endpoints
    path('api/webhooks/', include('webhooks.urls')),
]
```

#### **Superadmin URL Configuration**
```python
# backend/superadmin/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Superadmin API router
router = DefaultRouter()
router.register(r'tenants', views.TenantViewSet, basename='tenant')
router.register(r'domains', views.DomainViewSet, basename='domain')
router.register(r'users', views.SuperadminUserViewSet, basename='superadmin-user')

urlpatterns = [
    # API endpoints
    path('', include(router.urls)),
    
    # Management endpoints
    path('manage/tenants/', include('tenant_management.urls')),
    path('manage/billing/', include('billing.urls')),
    path('manage/analytics/', include('analytics.urls')),
    
    # System endpoints
    path('system/health/', include('system_health.urls')),
    path('system/logs/', include('system_logs.urls')),
]
```

### **3. URL Patterns**

#### **Tenant-Specific URL Patterns**
```python
# backend/tenants/urls.py (continued)
from django.views.generic import TemplateView

# Additional URL patterns
urlpatterns += [
    # Dashboard
    path('dashboard/', TemplateView.as_view(template_name='dashboard/index.html'), name='dashboard'),
    
    # User management
    path('users/', include('user_management.urls')),
    
    # Settings
    path('settings/', include('settings.urls')),
    
    # Reports
    path('reports/', include('reports.urls')),
    
    # API documentation
    path('api/docs/', include('drf_spectacular.urls')),
]
```

#### **Health Check URLs**
```python
# backend/health/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.health_check, name='health_check'),
    path('detailed/', views.detailed_health_check, name='detailed_health_check'),
    path('database/', views.database_health_check, name='database_health_check'),
    path('cache/', views.cache_health_check, name='cache_health_check'),
]
```

### **4. URL Resolvers**

#### **Tenant URL Resolver**
```python
# backend/tenants/url_resolvers.py
from django.urls import URLResolver, URLPattern
from django.conf import settings

class TenantURLResolver(URLResolver):
    """
    Custom URL resolver for tenant-specific URLs.
    """
    
    def __init__(self, url_patterns, app_name=None, namespace=None):
        super().__init__(url_patterns, app_name, namespace)
        self.tenant_required = True
    
    def resolve(self, path, urlconf=None):
        """Resolve URL with tenant context."""
        # Add tenant context to resolution
        match = super().resolve(path, urlconf)
        if hasattr(match, 'kwargs'):
            match.kwargs['tenant_required'] = self.tenant_required
        return match

class PublicURLResolver(URLResolver):
    """
    URL resolver for public schema URLs.
    """
    
    def __init__(self, url_patterns, app_name=None, namespace=None):
        super().__init__(url_patterns, app_name, namespace)
        self.tenant_required = False
```

### **5. URL Configuration Functions**

#### **URL Configuration Helper**
```python
# backend/tenants/url_helpers.py
from django.urls import path, include
from django.conf import settings

def get_tenant_urls():
    """Get tenant-specific URL patterns."""
    return [
        path('api/', include('tenants.urls')),
        path('dashboard/', include('dashboard.urls')),
        path('users/', include('user_management.urls')),
        path('settings/', include('settings.urls')),
    ]

def get_public_urls():
    """Get public schema URL patterns."""
    return [
        path('admin/', include('django.contrib.admin.urls')),
        path('api/superadmin/', include('superadmin.urls')),
        path('api/health/', include('health.urls')),
    ]

def get_shared_urls():
    """Get shared URL patterns."""
    return [
        path('api/auth/', include('authentication.urls')),
        path('api/docs/', include('drf_spectacular.urls')),
    ]
```

### **6. URL Middleware Integration**

#### **URL Processing Middleware**
```python
# backend/tenants/middleware.py (continued)
class URLProcessingMiddleware(MiddlewareMixin):
    """
    Middleware to process URLs based on tenant context.
    """
    
    def process_request(self, request):
        """Process URL based on tenant context."""
        if hasattr(request, 'tenant') and request.tenant:
            # Add tenant prefix to URLs if needed
            if not request.path.startswith('/api/'):
                # Add tenant context to non-API URLs
                request.tenant_url_prefix = f"/{request.tenant.schema_name}"
        
        return None
    
    def process_response(self, request, response):
        """Process response URLs."""
        if hasattr(request, 'tenant') and request.tenant:
            # Add tenant context to response URLs if needed
            if hasattr(response, 'context_data'):
                response.context_data['tenant'] = request.tenant
        
        return response
```

### **7. URL Validation**

#### **URL Validation Functions**
```python
# backend/tenants/url_validators.py
from django.core.exceptions import ValidationError
from django.urls import reverse, NoReverseMatch
from .models import Client

def validate_tenant_url(url_name, tenant=None, **kwargs):
    """Validate that a URL can be resolved for a tenant."""
    try:
        if tenant:
            # Add tenant context to URL resolution
            kwargs['tenant'] = tenant
            kwargs['schema_name'] = tenant.schema_name
        
        reverse(url_name, kwargs=kwargs)
        return True
    except NoReverseMatch:
        return False

def get_tenant_url(url_name, tenant, **kwargs):
    """Get URL for a specific tenant."""
    if not tenant:
        raise ValidationError("Tenant is required")
    
    try:
        kwargs['tenant'] = tenant
        kwargs['schema_name'] = tenant.schema_name
        return reverse(url_name, kwargs=kwargs)
    except NoReverseMatch as e:
        raise ValidationError(f"URL '{url_name}' not found for tenant: {e}")

def validate_tenant_domain(domain, tenant):
    """Validate that a domain belongs to a tenant."""
    try:
        tenant_domain = tenant.domains.get(domain=domain)
        return tenant_domain.is_primary
    except tenant.domains.model.DoesNotExist:
        return False
```

### **8. URL Testing**

#### **URL Testing Functions**
```python
# backend/tenants/tests/test_urls.py
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import Client, Domain

User = get_user_model()

class TenantURLTests(TestCase):
    def setUp(self):
        """Set up test data."""
        # Create test tenant
        self.tenant = Client.objects.create(
            name='Test Tenant',
            schema_name='test_tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create test domain
        self.domain = Domain.objects.create(
            domain='test.localhost',
            tenant=self.tenant,
            is_primary=True
        )
        
        # Create test user
        self.user = User.objects.create_user(
            username='testuser@1',
            email='test@example.com',
            password='testpass123',
            tenant=self.tenant
        )
    
    def test_tenant_api_urls(self):
        """Test tenant API URLs."""
        urls_to_test = [
            'api:tenant-user-list',
            'api:tenant-role-list',
            'api:tenant-permission-list',
        ]
        
        for url_name in urls_to_test:
            try:
                url = reverse(url_name)
                self.assertIsNotNone(url)
            except Exception as e:
                self.fail(f"URL {url_name} failed: {e}")
    
    def test_tenant_dashboard_urls(self):
        """Test tenant dashboard URLs."""
        url = reverse('dashboard')
        self.assertIsNotNone(url)
    
    def test_tenant_settings_urls(self):
        """Test tenant settings URLs."""
        url = reverse('settings')
        self.assertIsNotNone(url)
```

This focused file provides all essential middleware and routing for Phase 2 while maintaining compliance with our coding standards and documentation guidelines. 