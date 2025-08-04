from django.test import TestCase, Client as TestClient, override_settings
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
    
    def test_tenant_models_work(self):
        """Test that tenant models work correctly."""
        self.assertEqual(self.public_tenant.name, 'Public')
        self.assertEqual(self.tenant.name, 'Test Tenant')
        self.assertEqual(self.public_domain.domain, 'api-test.localhost')
        self.assertEqual(self.domain.domain, 'test.localhost')
    
    def test_tenant_schema_generation(self):
        """Test that tenant schema names are generated correctly."""
        self.assertEqual(self.public_tenant.schema_name, 'public')
        self.assertEqual(self.tenant.schema_name, 'test_tenant')
    
    def test_tenant_relationships(self):
        """Test that tenant relationships work correctly."""
        self.assertEqual(self.public_domain.tenant, self.public_tenant)
        self.assertEqual(self.domain.tenant, self.tenant)
        self.assertTrue(self.public_domain.is_primary)
        self.assertTrue(self.domain.is_primary)
    
    def test_tenant_user_creation_with_tenant(self):
        """Test that tenant users can be created with tenant relationship."""
        user = TenantUser.objects.create(
            username='testuser',
            email='test@example.com',
            tenant=self.tenant
        )
        self.assertEqual(user.tenant, self.tenant)
        self.assertEqual(user.username, f'testuser@{self.tenant.id}')
        self.assertEqual(user.email, 'test@example.com')
