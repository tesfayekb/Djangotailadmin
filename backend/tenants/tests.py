from django.test import TestCase, Client as TestClient
from django.urls import reverse
from .models import Client, Domain, TenantUser
from datetime import date

# Create your tests here.

class TenantModelTests(TestCase):
    """Test cases for tenant models."""
    
    def setUp(self):
        """Set up test data."""
        # Create public tenant for shared schema
        self.public_tenant = Client.objects.create(
            name='Public',
            paid_until=date(2024, 12, 31),
            on_trial=False,
            schema_name='public'
        )
        self.public_domain = Domain.objects.create(
            domain='api-test.localhost',
            tenant=self.public_tenant,
            is_primary=True
        )
        
        # Create test tenant
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until=date(2024, 12, 31),
            on_trial=True
        )
        self.domain = Domain.objects.create(
            domain='test.localhost',
            tenant=self.tenant,
            is_primary=True
        )
        
        self.client = TestClient()
    
    def test_tenant_creation(self):
        """Test that tenant is created correctly."""
        self.assertEqual(self.tenant.name, 'Test Tenant')
        self.assertTrue(self.tenant.on_trial)
        self.assertEqual(self.tenant.schema_name, 'test_tenant')
    
    def test_domain_creation(self):
        """Test that domain is created correctly."""
        self.assertEqual(self.domain.domain, 'test.localhost')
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
        self.assertIn(str(self.tenant.id), user.username)

class TenantAPITests(TestCase):
    """Test cases for tenant API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        # Create public tenant for shared schema
        self.public_tenant = Client.objects.create(
            name='Public',
            paid_until=date(2024, 12, 31),
            on_trial=False,
            schema_name='public'
        )
        self.public_domain = Domain.objects.create(
            domain='api-test.localhost',
            tenant=self.public_tenant,
            is_primary=True
        )
        
        # Create test tenant
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until=date(2024, 12, 31),
            on_trial=True
        )
        self.domain = Domain.objects.create(
            domain='test.localhost',
            tenant=self.tenant,
            is_primary=True
        )
        
        self.client = TestClient()
    
    def test_health_check(self):
        """Test health check endpoint."""
        response = self.client.get('/api/public/health/', HTTP_HOST='api-test.localhost')
        self.assertEqual(response.status_code, 200)
        self.assertIn('status', response.json())
    
    def test_tenant_list(self):
        """Test tenant list endpoint."""
        response = self.client.get('/api/public/tenants/', HTTP_HOST='api-test.localhost')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('tenants', data)
        self.assertEqual(len(data['tenants']), 2)  # public + test tenant
    
    def test_tenant_detail(self):
        """Test tenant detail endpoint."""
        response = self.client.get(f'/api/public/tenants/{self.tenant.id}/', HTTP_HOST='api-test.localhost')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['name'], 'Test Tenant')
    
    def test_tenant_not_found(self):
        """Test tenant detail with non-existent tenant."""
        response = self.client.get('/api/public/tenants/999/', HTTP_HOST='api-test.localhost')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()['error'], 'Tenant not found')
