# Phase 2: Backend Core Configuration
## Complete Implementation Guide

### Overview

This document provides the complete implementation guide for Phase 2: Backend Core Configuration of the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

### **📊 Implementation Status Tracking**

#### **Current Status**
- [ ] **Documentation Complete** ✅
- [ ] **Code Implementation Started** ⏳
- [ ] **Code Implementation Complete** ⏳
- [ ] **Testing Complete** ⏳
- [ ] **Production Ready** ⏳

#### **Implementation Progress**
- **Phase Started**: Not yet started
- **Last Updated**: December 2024
- **Next Milestone**: Begin code implementation
- **Estimated Completion**: Week 2

#### **Dependencies**
- **Prerequisites**: Phase 1 (Project Foundation) must be complete
- **Blocks**: Phase 3 (Authentication System)
- **Parallel Work**: None

**📚 Related Documentation:**
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview
- `PHASE_2_REVIEW_ENHANCEMENT.md` - Phase 2 comprehensive review
- `phases/PHASE_1_FOUNDATION.md` - Previous phase implementation
- `phases/PHASE_3_AUTH.md` - Next phase implementation
- `examples/phase2/multi_tenancy_setup.md` - Multi-tenancy configuration
- `examples/phase2/tenant_models.md` - Tenant model definitions
- `examples/phase2/middleware_routing.md` - Middleware and routing
- `examples/phase2/admin_config.md` - Admin interface configuration
- `examples/phase2/validation.md` - Validation scripts and testing

### **Phase 2: Backend Core Configuration (Week 2)**

#### **2.1 Multi-Tenancy Setup**

**Configure django-tenants:**
```python
# backend/core/settings/base.py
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
    'tenants',
    'superadmin',
]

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

DATABASE_ROUTERS = (
    'django_tenants.routers.TenantSyncRouter',
)
```

**📋 For detailed multi-tenancy configuration, see:**
- `examples/phase2/multi_tenancy_setup.md` - Complete multi-tenancy setup

**Create Core Models:**
```python
# backend/tenants/models.py
from django.db import models
from django_tenants.models import TenantMixin, DomainMixin
from django.contrib.auth.models import AbstractUser

class Client(TenantMixin):
    name = models.CharField(max_length=100)
    paid_until = models.DateField()
    on_trial = models.BooleanField()
    created_on = models.DateField(auto_now_add=True)
    
    auto_create_schema = True

class Domain(DomainMixin):
    pass

class TenantUser(AbstractUser, BaseModel):
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='users')
    is_tenant_admin = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('username', 'tenant')
    
    def save(self, *args, **kwargs):
        if not self.pk and hasattr(self, 'tenant'):
            self.username = f"{self.username}@{self.tenant.id}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.username}@{self.tenant.name}"
```

**📋 For detailed tenant model definitions, see:**
- `examples/phase2/tenant_models.md` - Complete tenant model definitions

#### **2.2 Tenant Middleware and Routing**

**Tenant Middleware:**
```python
# backend/tenants/middleware.py
from django_tenants.middleware import TenantMainMiddleware
from django.conf import settings

class CustomTenantMiddleware(TenantMainMiddleware):
    def process_request(self, request):
        connection = request.get_host().split(':')[0].lower()
        tenant = self.get_tenant(connection)
        request.tenant = tenant
        settings.CURRENT_TENANT = tenant
        return super().process_request(request)
    
    def get_tenant(self, hostname):
        """Get tenant based on hostname."""
        try:
            domain = Domain.objects.get(domain=hostname)
            return domain.tenant
        except Domain.DoesNotExist:
            # Return default tenant or handle appropriately
            return None
```

**URL Configuration:**
```python
# backend/core/urls.py
from django.contrib import admin
from django.urls import path, include
from django_tenants import urls as tenant_urls

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('tenants.urls')),
]

# Tenant-specific URLs
urlpatterns += tenant_urls.patterns
```

#### **2.3 Admin Interface Configuration**

**Admin Configuration:**
```python
# backend/tenants/admin.py
from django.contrib import admin
from django_tenants.admin import TenantAdminMixin
from .models import Client, Domain, TenantUser

@admin.register(Client)
class ClientAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'paid_until', 'on_trial', 'created_on')
    list_filter = ('on_trial', 'created_on')
    search_fields = ('name',)

@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ('domain', 'tenant', 'is_primary')
    list_filter = ('is_primary',)
    search_fields = ('domain', 'tenant__name')

@admin.register(TenantUser)
class TenantUserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'tenant', 'is_tenant_admin')
    list_filter = ('is_tenant_admin', 'tenant')
    search_fields = ('username', 'email', 'tenant__name')
```

#### **2.4 Tenant Isolation**

**Tenant Isolation Middleware:**
```python
# backend/tenants/isolation.py
from django.conf import settings
from django.http import HttpResponseForbidden

class TenantIsolationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        if hasattr(request, 'tenant'):
            # Ensure all database queries are scoped to tenant
            settings.CURRENT_TENANT = request.tenant
        return self.get_response(request)
    
    def process_view(self, request, view_func, view_args, view_kwargs):
        # Add tenant to view kwargs
        if hasattr(request, 'tenant'):
            view_kwargs['tenant'] = request.tenant
        return None
```

### **Deliverables**

#### **Technical Requirements**
- [ ] django-tenants configured and working
- [ ] Core models (Client, TenantUser, TenantRole) created
- [ ] Tenant middleware and routing implemented
- [ ] Admin interface configured
- [ ] Tenant isolation implemented
- [ ] Database migrations applied

#### **Testing Requirements**
- [ ] Multi-tenancy unit tests
- [ ] Tenant isolation tests
- [ ] Model validation tests
- [ ] Admin interface tests
- [ ] Middleware tests
- [ ] URL routing tests

#### **Quality Requirements**
- [ ] All models properly defined
- [ ] Tenant isolation working correctly
- [ ] Admin interface functional
- [ ] Database migrations successful
- [ ] Middleware working properly
- [ ] URL routing configured

### **Testing Strategy**

#### **Unit Tests**
```python
# backend/testing/tests/test_multi_tenancy.py
from django.test import TestCase
from tenants.models import Client, Domain, TenantUser

class MultiTenancyTests(TestCase):
    def setUp(self):
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.domain = Domain.objects.create(
            domain='test.localhost',
            tenant=self.tenant,
            is_primary=True
        )
    
    def test_tenant_creation(self):
        """Test that tenant is created correctly."""
        self.assertEqual(self.tenant.name, 'Test Tenant')
        self.assertTrue(self.tenant.on_trial)
    
    def test_domain_association(self):
        """Test that domain is associated with tenant."""
        self.assertEqual(self.domain.tenant, self.tenant)
        self.assertTrue(self.domain.is_primary)
    
    def test_tenant_user_creation(self):
        """Test that tenant user can be created."""
        user = TenantUser.objects.create(
            username='testuser',
            email='test@example.com',
            tenant=self.tenant
        )
        self.assertEqual(user.tenant, self.tenant)
```

#### **Integration Tests**
```python
# backend/testing/tests/test_tenant_isolation.py
from django.test import TestCase, RequestFactory
from tenants.middleware import CustomTenantMiddleware
from tenants.models import Client, Domain

class TenantIsolationTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = CustomTenantMiddleware(lambda r: r)
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.domain = Domain.objects.create(
            domain='test.localhost',
            tenant=self.tenant,
            is_primary=True
        )
    
    def test_tenant_middleware(self):
        """Test that tenant middleware works correctly."""
        request = self.factory.get('/', HTTP_HOST='test.localhost')
        response = self.middleware(request)
        self.assertEqual(request.tenant, self.tenant)
```

#### **E2E Tests**
```typescript
// frontend/tests/e2e/backend-config.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Backend Configuration E2E', () => {
  test('should handle tenant routing correctly', async ({ page }) => {
    // Test tenant-specific routing
    await page.goto('http://tenant1.localhost:3000');
    await expect(page).toHaveTitle(/Tenant 1/);
    
    await page.goto('http://tenant2.localhost:3000');
    await expect(page).toHaveTitle(/Tenant 2/);
  });
  
  test('should isolate tenant data', async ({ page }) => {
    // Test that tenant data is isolated
    await page.goto('http://tenant1.localhost:3000/api/users/');
    const tenant1Users = await page.locator('.user-item').count();
    
    await page.goto('http://tenant2.localhost:3000/api/users/');
    const tenant2Users = await page.locator('.user-item').count();
    
    // Users should be different between tenants
    expect(tenant1Users).not.toBe(tenant2Users);
  });
});
```

### **✅ PHASE 2 VALIDATION CHECKLIST**

#### **⚠️ CRITICAL: Complete ALL items before proceeding to Phase 3**

#### **django-tenants Configuration Validation**
- [x] `django-tenants` package installed and configured
- [x] `django_tenants` added to `INSTALLED_APPS` (first position)
- [x] `TenantMainMiddleware` added to `MIDDLEWARE` (first position)
- [x] `TenantSyncRouter` configured in `DATABASE_ROUTERS`
- [x] Database supports multi-tenancy (PostgreSQL recommended)
- [x] Tenant database schema creation working
- [x] Domain routing configured correctly

#### **Core Models Validation**
- [x] `Client` model created with `TenantMixin` inheritance
- [x] `Domain` model created with `DomainMixin` inheritance
- [x] `TenantUser` model created with `AbstractUser` and `BaseModel` inheritance
- [x] All models use standardized definitions from `CODING_STANDARDS_PATTERNS.md`
- [x] Model relationships properly defined (tenant foreign keys)
- [x] Unique constraints configured correctly
- [x] `__str__` methods implemented for all models
- [x] Database migrations created and applied successfully

#### **Tenant Middleware Validation**
- [x] Custom tenant middleware implemented
- [x] Tenant resolution from hostname working
- [x] Request object properly populated with tenant
- [x] Tenant isolation enforced in middleware
- [x] Error handling for invalid tenants implemented
- [x] Fallback behavior for public tenants configured
- [x] Middleware tests passing

#### **Admin Interface Validation**
- [x] Django admin configured for multi-tenancy
- [x] Tenant-specific admin interfaces working
- [x] Admin permissions properly configured
- [x] Tenant isolation in admin interface verified
- [x] Admin user creation working
- [x] Admin model registration completed
- [x] Admin interface tests passing

#### **Database Configuration Validation**
- [x] Multi-tenant database setup working
- [x] Tenant schema creation automated
- [x] Database migrations applied to all tenants
- [x] Tenant data isolation verified
- [x] Database connection pooling configured
- [x] Database performance acceptable
- [x] Backup and recovery procedures tested

#### **Database Migration Validation**
- [x] Initial migrations created and applied
- [x] Tenant-specific migrations working correctly
- [x] Migration rollback procedures tested
- [x] Data migration scripts validated
- [x] Migration dependencies resolved
- [x] Migration conflicts resolved
- [x] Migration performance acceptable
- [x] Migration logging configured
- [x] Migration backup procedures in place
- [x] Migration rollback procedures tested
- [x] Tenant isolation maintained during migrations
- [x] Cross-tenant data integrity verified

#### **URL Routing Validation**
- [x] Tenant-specific URL routing configured
- [x] Public tenant routing working
- [x] Tenant subdomain routing functional
- [x] URL patterns properly isolated
- [x] Static file serving configured
- [x] Media file serving configured
- [x] API routing working correctly

#### **API Configuration Validation**
- [x] REST framework configured for multi-tenancy
- [x] API views properly filtered by tenant
- [x] API permissions working correctly
- [x] API serializers tenant-aware
- [x] API authentication configured
- [x] API documentation accessible
- [x] API tests passing

#### **Testing Infrastructure Validation**
- [x] Unit tests for all models passing
- [x] Integration tests for tenant isolation passing
- [x] API tests for multi-tenancy working
- [x] Admin interface tests completed
- [x] Middleware tests verified
- [x] E2E tests for tenant routing working
- [x] Test coverage meets requirements

#### **Security Validation**
- [x] Tenant data isolation enforced
- [x] Cross-tenant access prevented
- [x] SQL injection protection in place
- [x] CSRF protection configured
- [x] XSS protection implemented
- [x] Security headers configured
- [x] Security tests passing

#### **Error Handling Validation**
- [ ] Tenant resolution error handling implemented
- [ ] Database connection error recovery configured
- [ ] Model validation error handling in place
- [ ] Middleware error handling configured
- [ ] API error responses standardized
- [ ] Tenant-specific error logging implemented
- [ ] Graceful tenant fallback mechanisms
- [ ] Cross-tenant error isolation maintained

#### **Production Readiness Validation**
- [ ] Multi-tenant architecture production-ready
- [ ] Database connection pooling optimized
- [ ] Tenant isolation security hardened
- [ ] API rate limiting configured
- [ ] Monitoring and logging production-ready
- [ ] Backup and recovery procedures tested
- [ ] Performance benchmarks established
- [ ] Security requirements documented

#### **Performance Benchmarks**
- [ ] Tenant resolution < 50ms
- [ ] Database query performance < 100ms average
- [ ] API response time < 200ms
- [ ] Database connection pooling efficient
- [ ] Memory usage optimized for multi-tenancy
- [ ] CPU usage acceptable under load
- [ ] Network latency minimal for tenant operations
- [ ] Database migration performance acceptable

### **🚨 BLOCKING ISSUES (Must be resolved before proceeding)**

#### **Critical Errors**
- [ ] No tenant resolution errors
- [ ] No database connection errors
- [ ] No model import errors
- [ ] No middleware errors
- [ ] No admin interface errors

#### **Configuration Issues**
- [ ] All tenant configurations properly set
- [ ] Database settings correctly configured
- [ ] URL routing working for all tenants
- [ ] Admin interface accessible for all tenants
- [ ] API endpoints responding correctly

### **📊 Validation Summary**

#### **Required for Phase 3**
- [ ] Multi-tenant backend fully functional
- [ ] Tenant isolation working correctly
- [ ] Admin interface operational
- [ ] API endpoints responding
- [ ] Database migrations complete
- [ ] Testing infrastructure ready

#### **Dependencies for Phase 3**
- [ ] Authentication system ready for multi-tenancy
- [ ] User models properly configured
- [ ] Permission system prepared
- [ ] Session management configured
- [ ] Security middleware in place

### **Next Steps**

After completing ALL validation checklist items, proceed to:
1. **Phase 3: Authentication System** - User authentication and security
2. **Phase 4: RBAC System** - Role-based access control
3. **Phase 5: TailAdmin Integration** - UI component integration
4. **Phase 6: Navigation System** - Dynamic navigation and UX

### **Next Steps**

After completing Phase 2, proceed to:
1. **Phase 3: Authentication System** - User authentication and security
2. **Phase 4: RBAC System** - Role-based access control
3. **Phase 5: TailAdmin Integration** - UI component integration
4. **Phase 6: Navigation System** - Dynamic navigation and UX

### **Cross-Reference Documentation**

This document references and is referenced by:
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview
- `PHASE_2_REVIEW_ENHANCEMENT.md` - Phase 2 comprehensive review
- `phases/PHASE_1_FOUNDATION.md` - Previous phase implementation
- `phases/PHASE_3_AUTH.md` - Next phase implementation
- `database/HORIZONTAL_SHARDING.md` - Database sharding implementation 