"""
Base test classes for Django backend testing infrastructure.
This file contains reusable test base classes for Phase 7 testing.
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token
from tenants.models import Client, TenantUser, TenantRole
from guardian.shortcuts import assign_perm
import factory
from factory.django import DjangoModelFactory

User = get_user_model()


class BaseTestCase(TestCase):
    """
    Base test case for Django model and view tests.
    Provides common setup for tenant-based testing.
    """
    
    def setUp(self):
        """Set up test data for each test."""
        super().setUp()
        
        # Create test client
        self.client_instance = Client.objects.create(
            name='Test Client',
            paid_until='2024-12-31',
            on_trial=False,
            schema_name='test_client'
        )
        
        # Create test user
        self.user = TenantUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User',
            tenant_id=self.client_instance.id
        )
        
        # Create test roles
        self.admin_role = TenantRole.objects.create(
            name='Admin',
            tenant_id=self.client_instance.id,
            description='Administrator role'
        )
        
        self.user_role = TenantRole.objects.create(
            name='User',
            tenant_id=self.client_instance.id,
            description='Regular user role'
        )
    
    def tearDown(self):
        """Clean up test data after each test."""
        super().tearDown()
        # Cleanup is handled by Django's test database


class BaseAPITestCase(APITestCase):
    """
    Base test case for API endpoint tests.
    Provides authentication and common API testing utilities.
    """
    
    def setUp(self):
        """Set up test data for API tests."""
        super().setUp()
        
        # Create test client
        self.client_instance = Client.objects.create(
            name='Test Client',
            paid_until='2024-12-31',
            on_trial=False,
            schema_name='test_client'
        )
        
        # Create test user
        self.user = TenantUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User',
            tenant_id=self.client_instance.id
        )
        
        # Create authentication token
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')
        
        # Create test roles
        self.admin_role = TenantRole.objects.create(
            name='Admin',
            tenant_id=self.client_instance.id,
            description='Administrator role'
        )
        
        self.user_role = TenantRole.objects.create(
            name='User',
            tenant_id=self.client_instance.id,
            description='Regular user role'
        )
    
    def authenticate_user(self, user=None):
        """Authenticate a specific user for API tests."""
        if user is None:
            user = self.user
        
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        return token
    
    def unauthenticate(self):
        """Remove authentication for API tests."""
        self.client.credentials()


class BaseTenantTestCase(BaseTestCase):
    """
    Base test case for multi-tenant specific tests.
    Provides tenant isolation and tenant-specific utilities.
    """
    
    def setUp(self):
        """Set up test data for tenant-specific tests."""
        super().setUp()
        
        # Create additional test tenants
        self.client_2 = Client.objects.create(
            name='Test Client 2',
            paid_until='2024-12-31',
            on_trial=True,
            schema_name='test_client_2'
        )
        
        self.client_3 = Client.objects.create(
            name='Test Client 3',
            paid_until='2023-12-31',  # Expired
            on_trial=False,
            schema_name='test_client_3'
        )
        
        # Create users for different tenants
        self.user_2 = TenantUser.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User 2',
            tenant_id=self.client_2.id
        )
    
    def switch_tenant(self, tenant):
        """Switch to a different tenant for testing."""
        self.client_instance = tenant
        self.user.tenant_id = tenant.id
        self.user.save()


class BasePermissionTestCase(BaseTenantTestCase):
    """
    Base test case for permission and RBAC tests.
    Provides permission assignment utilities.
    """
    
    def setUp(self):
        """Set up test data for permission tests."""
        super().setUp()
        
        # Create additional roles
        self.manager_role = TenantRole.objects.create(
            name='Manager',
            tenant_id=self.client_instance.id,
            description='Manager role'
        )
        
        self.viewer_role = TenantRole.objects.create(
            name='Viewer',
            tenant_id=self.client_instance.id,
            description='Viewer role'
        )
        
        # Create users with different roles
        self.admin_user = TenantUser.objects.create_user(
            username='adminuser',
            email='admin@example.com',
            password='testpass123',
            first_name='Admin',
            last_name='User',
            tenant_id=self.client_instance.id
        )
        
        self.manager_user = TenantUser.objects.create_user(
            username='manageruser',
            email='manager@example.com',
            password='testpass123',
            first_name='Manager',
            last_name='User',
            tenant_id=self.client_instance.id
        )
    
    def assign_permission(self, user, permission, obj=None):
        """Assign a permission to a user."""
        if obj:
            assign_perm(permission, user, obj)
        else:
            assign_perm(permission, user)
    
    def assign_role(self, user, role):
        """Assign a role to a user."""
        # This would need to be implemented based on your role assignment logic
        pass


class BaseFactoryTestCase(BaseTestCase):
    """
    Base test case for factory-based tests.
    Provides factory utilities for test data generation.
    """
    
    def setUp(self):
        """Set up test data for factory-based tests."""
        super().setUp()
        # Additional factory setup can be added here


# Factory classes for test data generation
class UserFactory(DjangoModelFactory):
    """Factory for creating test users."""
    
    class Meta:
        model = TenantUser
    
    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.LazyAttribute(lambda obj: f'{obj.username}@example.com')
    password = factory.PostGenerationMethodCall('set_password', 'testpass123')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    is_active = True
    tenant_id = factory.Sequence(lambda n: n + 1)


class ClientFactory(DjangoModelFactory):
    """Factory for creating test clients."""
    
    class Meta:
        model = Client
    
    name = factory.Faker('company')
    paid_until = factory.Faker('future_date', end_date='+1y')
    on_trial = factory.Faker('boolean', chance_of_getting_true=20)
    schema_name = factory.Sequence(lambda n: f'test_client_{n}')


class TenantRoleFactory(DjangoModelFactory):
    """Factory for creating test tenant roles."""
    
    class Meta:
        model = TenantRole
    
    name = factory.Faker('job')
    tenant_id = factory.Sequence(lambda n: n + 1)
    description = factory.Faker('text', max_nb_chars=100) 