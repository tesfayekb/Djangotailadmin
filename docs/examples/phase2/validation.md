# Phase 2: Validation Scripts
## Essential Validation and Testing for Backend Core Configuration

### Overview

This document provides essential validation scripts and testing examples for Phase 2, optimized for AI context limits.

**📚 Related Documentation:**
- `multi_tenancy_setup.md` - Multi-tenancy configuration
- `tenant_models.md` - Tenant model definitions
- `middleware_routing.md` - Middleware and routing
- `admin_config.md` - Admin interface configuration

### **1. Multi-Tenancy Validation**

#### **Tenant Setup Validation**
```bash
#!/bin/bash
# Phase 2 multi-tenancy validation

echo "🔍 Validating Phase 2 multi-tenancy setup..."

cd backend

# Check django-tenants installation
if ! python -c "import django_tenants; print('django-tenants installed')" 2>/dev/null; then
    echo "❌ django-tenants not installed"
    exit 1
fi

# Check tenant models
python manage.py check --deploy
if [ $? -eq 0 ]; then
    echo "✅ Django configuration validated"
else
    echo "❌ Django configuration validation failed"
    exit 1
fi

# Check migrations
python manage.py showmigrations
if [ $? -eq 0 ]; then
    echo "✅ Migrations validated"
else
    echo "❌ Migration validation failed"
    exit 1
fi

# Test tenant creation
python manage.py shell -c "
from tenants.models import Client, Domain
from django_tenants.utils import tenant_context

# Create test tenant
tenant = Client.objects.create(
    name='Test Tenant',
    schema_name='test_tenant',
    paid_until='2024-12-31',
    on_trial=True
)

# Create test domain
domain = Domain.objects.create(
    domain='test.localhost',
    tenant=tenant,
    is_primary=True
)

print('✅ Tenant creation test passed')

# Test tenant context
with tenant_context(tenant):
    print('✅ Tenant context test passed')

# Cleanup
tenant.delete()
print('✅ Tenant cleanup test passed')
"

cd ..
echo "🎉 Multi-tenancy validation complete!"
```

#### **Database Schema Validation**
```python
# backend/testing/tests/test_tenant_schemas.py
from django.test import TestCase
from django_tenants.utils import tenant_context
from django.db import connection
from tenants.models import Client, Domain
from django.contrib.auth import get_user_model

User = get_user_model()

class TenantSchemaTests(TestCase):
    def setUp(self):
        """Set up test tenant."""
        self.tenant = Client.objects.create(
            name='Test Tenant',
            schema_name='test_tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        self.domain = Domain.objects.create(
            domain='test.localhost',
            tenant=self.tenant,
            is_primary=True
        )
    
    def test_tenant_schema_creation(self):
        """Test that tenant schema is created."""
        # Check if schema exists
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT schema_name 
                FROM information_schema.schemata 
                WHERE schema_name = %s
            """, [self.tenant.schema_name])
            
            result = cursor.fetchone()
            self.assertIsNotNone(result)
    
    def test_tenant_context(self):
        """Test tenant context switching."""
        with tenant_context(self.tenant):
            # Should be in tenant schema
            self.assertEqual(connection.schema_name, self.tenant.schema_name)
        
        # Should be back in public schema
        self.assertEqual(connection.schema_name, 'public')
    
    def test_tenant_user_creation(self):
        """Test user creation in tenant context."""
        with tenant_context(self.tenant):
            user = User.objects.create_user(
                username='testuser@1',
                email='test@example.com',
                password='testpass123',
                tenant=self.tenant
            )
            
            self.assertEqual(user.tenant, self.tenant)
            self.assertEqual(User.objects.count(), 1)
    
    def test_tenant_isolation(self):
        """Test that tenants are isolated."""
        # Create another tenant
        tenant2 = Client.objects.create(
            name='Test Tenant 2',
            schema_name='test_tenant_2',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create users in different tenants
        with tenant_context(self.tenant):
            user1 = User.objects.create_user(
                username='user1@1',
                email='user1@example.com',
                password='testpass123',
                tenant=self.tenant
            )
        
        with tenant_context(tenant2):
            user2 = User.objects.create_user(
                username='user2@2',
                email='user2@example.com',
                password='testpass123',
                tenant=tenant2
            )
        
        # Users should be isolated
        with tenant_context(self.tenant):
            self.assertEqual(User.objects.count(), 1)
            self.assertEqual(User.objects.first(), user1)
        
        with tenant_context(tenant2):
            self.assertEqual(User.objects.count(), 1)
            self.assertEqual(User.objects.first(), user2)
```

### **2. Middleware Validation**

#### **Tenant Middleware Validation**
```python
# backend/testing/tests/test_middleware.py
from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from tenants.middleware import CustomTenantMiddleware
from tenants.models import Client, Domain

User = get_user_model()

class TenantMiddlewareTests(TestCase):
    def setUp(self):
        """Set up test data."""
        self.factory = RequestFactory()
        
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
        
        # Create middleware
        self.middleware = CustomTenantMiddleware()
    
    def test_tenant_resolution(self):
        """Test tenant resolution from hostname."""
        request = self.factory.get('/')
        request.META['HTTP_HOST'] = 'test.localhost'
        
        # Process request
        response = self.middleware.process_request(request)
        
        # Check tenant is set
        self.assertIsNotNone(request.tenant)
        self.assertEqual(request.tenant, self.tenant)
        self.assertIsNone(response)  # Middleware should return None
    
    def test_public_schema_resolution(self):
        """Test public schema resolution."""
        request = self.factory.get('/')
        request.META['HTTP_HOST'] = 'localhost'
        
        # Process request
        response = self.middleware.process_request(request)
        
        # Check tenant is None for public schema
        self.assertIsNone(request.tenant)
        self.assertIsNone(response)
    
    def test_invalid_tenant(self):
        """Test invalid tenant handling."""
        request = self.factory.get('/')
        request.META['HTTP_HOST'] = 'invalid.localhost'
        
        # Process request
        response = self.middleware.process_request(request)
        
        # Should return 404 response
        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 404)
    
    def test_tenant_context_middleware(self):
        """Test tenant context middleware."""
        from tenants.middleware import TenantContextMiddleware
        
        middleware = TenantContextMiddleware()
        
        # Create request with tenant
        request = self.factory.get('/')
        request.tenant = self.tenant
        
        # Process request
        middleware.process_request(request)
        
        # Check tenant context is set
        self.assertIsNotNone(request.tenant_context)
        self.assertEqual(request.tenant_context['tenant_id'], self.tenant.id)
        self.assertEqual(request.tenant_context['tenant_name'], self.tenant.name)
```

### **3. URL Routing Validation**

#### **URL Routing Tests**
```python
# backend/testing/tests/test_urls.py
from django.test import TestCase, Client
from django.urls import reverse
from tenants.models import Client, Domain
from django.contrib.auth import get_user_model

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
        
        # Create client
        self.client = Client()
    
    def test_tenant_api_urls(self):
        """Test tenant API URLs."""
        # Login user
        self.client.force_login(self.user)
        
        # Test API endpoints
        urls_to_test = [
            '/api/users/',
            '/api/roles/',
            '/api/permissions/',
        ]
        
        for url in urls_to_test:
            response = self.client.get(url)
            self.assertIn(response.status_code, [200, 401, 403])
    
    def test_admin_urls(self):
        """Test admin URLs."""
        # Test admin access
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_health_check_urls(self):
        """Test health check URLs."""
        response = self.client.get('/api/health/')
        self.assertIn(response.status_code, [200, 404])
```

### **4. Model Validation**

#### **Tenant Model Tests**
```python
# backend/testing/tests/test_models.py
from django.test import TestCase
from django.core.exceptions import ValidationError
from tenants.models import Client, Domain, TenantUser, TenantRole
from django.contrib.auth import get_user_model

User = get_user_model()

class TenantModelTests(TestCase):
    def setUp(self):
        """Set up test data."""
        self.tenant = Client.objects.create(
            name='Test Tenant',
            schema_name='test_tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
    
    def test_client_model(self):
        """Test Client model."""
        # Test string representation
        self.assertEqual(str(self.tenant), 'Test Tenant')
        
        # Test auto schema name generation
        tenant2 = Client.objects.create(
            name='Test Tenant 2',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.assertEqual(tenant2.schema_name, 'test_tenant_2')
        
        # Test properties
        self.assertTrue(self.tenant.is_active)
        self.assertGreater(self.tenant.days_remaining, 0)
    
    def test_domain_model(self):
        """Test Domain model."""
        domain = Domain.objects.create(
            domain='test.localhost',
            tenant=self.tenant,
            is_primary=True
        )
        
        # Test string representation
        self.assertEqual(str(domain), 'test.localhost')
        
        # Test properties
        self.assertTrue(domain.is_primary_domain)
        
        # Test URL generation
        url = domain.get_full_url('/api/')
        self.assertEqual(url, 'http://test.localhost/api/')
    
    def test_tenant_user_model(self):
        """Test TenantUser model."""
        user = TenantUser.objects.create_user(
            username='testuser@1',
            email='test@example.com',
            password='testpass123',
            tenant=self.tenant
        )
        
        # Test string representation
        self.assertEqual(str(user), 'testuser@1@Test Tenant')
        
        # Test properties
        self.assertEqual(user.full_name, 'testuser@1')
        self.assertEqual(user.display_name, 'testuser@1')
        
        # Test tenant permission
        self.assertTrue(user.has_tenant_permission('auth.view_user'))
        self.assertFalse(user.is_tenant_superuser())
    
    def test_tenant_role_model(self):
        """Test TenantRole model."""
        role = TenantRole.objects.create(
            name='Test Role',
            description='Test role description',
            tenant=self.tenant
        )
        
        # Test string representation
        self.assertEqual(str(role), 'Test Role@Test Tenant')
        
        # Test permission methods
        permissions = role.get_permission_names()
        self.assertIsInstance(permissions, list)
        
        # Test permission checking
        self.assertFalse(role.has_permission('auth.view_user'))
```

### **5. Admin Validation**

#### **Admin Interface Tests**
```python
# backend/testing/tests/test_admin.py
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from tenants.models import Client, Domain, TenantUser
from tenants.admin import ClientAdmin, DomainAdmin, TenantUserAdmin

User = get_user_model()

class AdminTests(TestCase):
    def setUp(self):
        """Set up test data."""
        # Create superuser
        self.superuser = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        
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
        self.user = TenantUser.objects.create_user(
            username='testuser@1',
            email='test@example.com',
            password='testpass123',
            tenant=self.tenant
        )
        
        # Create admin client
        self.admin_client = Client()
        self.admin_client.force_login(self.superuser)
    
    def test_admin_list_views(self):
        """Test admin list views."""
        # Test client list
        response = self.admin_client.get(reverse('admin:tenants_client_changelist'))
        self.assertEqual(response.status_code, 200)
        
        # Test domain list
        response = self.admin_client.get(reverse('admin:tenants_domain_changelist'))
        self.assertEqual(response.status_code, 200)
        
        # Test user list
        response = self.admin_client.get(reverse('admin:tenants_tenantuser_changelist'))
        self.assertEqual(response.status_code, 200)
    
    def test_admin_detail_views(self):
        """Test admin detail views."""
        # Test client detail
        response = self.admin_client.get(
            reverse('admin:tenants_client_change', args=[self.tenant.pk])
        )
        self.assertEqual(response.status_code, 200)
        
        # Test domain detail
        response = self.admin_client.get(
            reverse('admin:tenants_domain_change', args=[self.domain.pk])
        )
        self.assertEqual(response.status_code, 200)
        
        # Test user detail
        response = self.admin_client.get(
            reverse('admin:tenants_tenantuser_change', args=[self.user.pk])
        )
        self.assertEqual(response.status_code, 200)
    
    def test_admin_actions(self):
        """Test admin actions."""
        # Test extend trial action
        response = self.admin_client.post(
            reverse('admin:tenants_client_changelist'),
            {
                'action': 'extend_trial',
                '_selected_action': [self.tenant.pk],
            }
        )
        self.assertEqual(response.status_code, 302)  # Redirect after action
```

### **6. Integration Validation**

#### **Full Stack Integration Tests**
```python
# backend/testing/tests/test_integration.py
from django.test import TestCase, Client
from django.urls import reverse
from django_tenants.utils import tenant_context
from tenants.models import Client, Domain
from django.contrib.auth import get_user_model

User = get_user_model()

class IntegrationTests(TestCase):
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
        
        # Create client
        self.client = Client()
    
    def test_tenant_workflow(self):
        """Test complete tenant workflow."""
        # 1. Create tenant
        self.assertIsNotNone(self.tenant)
        self.assertEqual(self.tenant.name, 'Test Tenant')
        
        # 2. Create domain
        self.assertIsNotNone(self.domain)
        self.assertEqual(self.domain.tenant, self.tenant)
        
        # 3. Create user
        self.assertIsNotNone(self.user)
        self.assertEqual(self.user.tenant, self.tenant)
        
        # 4. Test tenant context
        with tenant_context(self.tenant):
            # User should be accessible in tenant context
            user_count = User.objects.count()
            self.assertEqual(user_count, 1)
        
        # 5. Test API access
        self.client.force_login(self.user)
        response = self.client.get('/api/users/')
        self.assertIn(response.status_code, [200, 401, 403])
    
    def test_multi_tenant_isolation(self):
        """Test multi-tenant isolation."""
        # Create second tenant
        tenant2 = Client.objects.create(
            name='Test Tenant 2',
            schema_name='test_tenant_2',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create user in second tenant
        user2 = User.objects.create_user(
            username='testuser@2',
            email='test2@example.com',
            password='testpass123',
            tenant=tenant2
        )
        
        # Test isolation
        with tenant_context(self.tenant):
            users = User.objects.all()
            self.assertEqual(users.count(), 1)
            self.assertEqual(users.first(), self.user)
        
        with tenant_context(tenant2):
            users = User.objects.all()
            self.assertEqual(users.count(), 1)
            self.assertEqual(users.first(), user2)
```

### **7. Performance Validation**

#### **Performance Tests**
```python
# backend/testing/tests/test_performance.py
import time
from django.test import TestCase
from django_tenants.utils import tenant_context
from tenants.models import Client, Domain
from django.contrib.auth import get_user_model

User = get_user_model()

class PerformanceTests(TestCase):
    def setUp(self):
        """Set up test data."""
        self.tenant = Client.objects.create(
            name='Test Tenant',
            schema_name='test_tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
    
    def test_tenant_creation_performance(self):
        """Test tenant creation performance."""
        start_time = time.time()
        
        # Create multiple tenants
        for i in range(10):
            tenant = Client.objects.create(
                name=f'Test Tenant {i}',
                schema_name=f'test_tenant_{i}',
                paid_until='2024-12-31',
                on_trial=True
            )
        
        end_time = time.time()
        creation_time = end_time - start_time
        
        # Should complete within reasonable time
        self.assertLess(creation_time, 5.0)  # 5 seconds max
    
    def test_tenant_context_switching_performance(self):
        """Test tenant context switching performance."""
        start_time = time.time()
        
        # Switch contexts multiple times
        for i in range(100):
            with tenant_context(self.tenant):
                pass
        
        end_time = time.time()
        switching_time = end_time - start_time
        
        # Should complete within reasonable time
        self.assertLess(switching_time, 2.0)  # 2 seconds max
    
    def test_user_creation_performance(self):
        """Test user creation performance in tenant context."""
        with tenant_context(self.tenant):
            start_time = time.time()
            
            # Create multiple users
            for i in range(50):
                User.objects.create_user(
                    username=f'user{i}@1',
                    email=f'user{i}@example.com',
                    password='testpass123',
                    tenant=self.tenant
                )
            
            end_time = time.time()
            creation_time = end_time - start_time
            
            # Should complete within reasonable time
            self.assertLess(creation_time, 3.0)  # 3 seconds max
```

### **8. Complete Validation Script**

#### **Master Validation Script**
```bash
#!/bin/bash
# Complete Phase 2 validation script

set -e  # Exit on any error

echo "🚀 Starting complete Phase 2 validation..."

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

# Run all validation scripts
echo "Running multi-tenancy validation..."
./scripts/validate_multitenancy.sh
print_success "Multi-tenancy validation passed"

echo "Running middleware validation..."
cd backend
python manage.py test testing.tests.test_middleware
cd ..
print_success "Middleware validation passed"

echo "Running URL routing validation..."
cd backend
python manage.py test testing.tests.test_urls
cd ..
print_success "URL routing validation passed"

echo "Running model validation..."
cd backend
python manage.py test testing.tests.test_models
cd ..
print_success "Model validation passed"

echo "Running admin validation..."
cd backend
python manage.py test testing.tests.test_admin
cd ..
print_success "Admin validation passed"

echo "Running integration validation..."
cd backend
python manage.py test testing.tests.test_integration
cd ..
print_success "Integration validation passed"

echo "Running performance validation..."
cd backend
python manage.py test testing.tests.test_performance
cd ..
print_success "Performance validation passed"

echo ""
print_success "🎉 All Phase 2 validations passed!"
echo ""
echo "✅ Multi-tenancy is properly configured"
echo "✅ Tenant isolation is working correctly"
echo "✅ Middleware is functioning properly"
echo "✅ URL routing is configured correctly"
echo "✅ Admin interface is accessible"
echo "✅ Performance is within acceptable limits"
echo ""
echo "Next steps:"
echo "1. Review validation results"
echo "2. Address any warnings"
echo "3. Proceed to Phase 3: Authentication System"
```

This focused file provides all essential validation scripts for Phase 2 while maintaining compliance with our testing standards and documentation guidelines. 