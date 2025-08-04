"""
Model tests for the tenants app.
Tests the Client, TenantUser, and TenantRole models.
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date, timedelta

from core.tests.base import BaseTestCase, UserFactory, ClientFactory, TenantRoleFactory
from tenants.models import Client, TenantUser, TenantRole

User = get_user_model()


class ClientModelTest(BaseTestCase):
    """Test cases for the Client model."""
    
    def test_client_creation(self):
        """Test that a client can be created successfully."""
        client = Client.objects.create(
            name='Test Company',
            paid_until='2024-12-31',
            on_trial=False,
            schema_name='test_company'
        )
        
        self.assertEqual(client.name, 'Test Company')
        self.assertEqual(client.schema_name, 'test_company')
        self.assertFalse(client.on_trial)
    
    def test_client_str_representation(self):
        """Test the string representation of a client."""
        client = Client.objects.create(
            name='Test Company',
            paid_until='2024-12-31',
            on_trial=False,
            schema_name='test_company'
        )
        
        self.assertEqual(str(client), 'Test Company')
    
    def test_client_trial_status(self):
        """Test client trial status logic."""
        # Test trial client
        trial_client = Client.objects.create(
            name='Trial Company',
            paid_until='2024-12-31',
            on_trial=True,
            schema_name='trial_company'
        )
        
        self.assertTrue(trial_client.on_trial)
        
        # Test paid client
        paid_client = Client.objects.create(
            name='Paid Company',
            paid_until='2024-12-31',
            on_trial=False,
            schema_name='paid_company'
        )
        
        self.assertFalse(paid_client.on_trial)
    
    def test_client_schema_name_uniqueness(self):
        """Test that schema names must be unique."""
        Client.objects.create(
            name='First Company',
            paid_until='2024-12-31',
            on_trial=False,
            schema_name='unique_schema'
        )
        
        # Try to create another client with the same schema name
        with self.assertRaises(Exception):  # Should raise IntegrityError
            Client.objects.create(
                name='Second Company',
                paid_until='2024-12-31',
                on_trial=False,
                schema_name='unique_schema'
            )


class TenantUserModelTest(BaseTestCase):
    """Test cases for the TenantUser model."""
    
    def test_tenant_user_creation(self):
        """Test that a tenant user can be created successfully."""
        tenant_user = TenantUser.objects.create_user(
            username='newuser',
            email='newuser@example.com',
            password='testpass123',
            first_name='New',
            last_name='User',
            tenant_id=self.client_instance.id
        )
        
        # The username gets modified to include tenant_id
        expected_username = f"newuser@{self.client_instance.id}"
        self.assertEqual(tenant_user.username, expected_username)
        self.assertEqual(tenant_user.tenant_id, self.client_instance.id)
        self.assertTrue(tenant_user.is_active)
    
    def test_tenant_user_str_representation(self):
        """Test the string representation of a tenant user."""
        tenant_user = TenantUser.objects.create_user(
            username='struser',
            email='struser@example.com',
            password='testpass123',
            tenant_id=self.client_instance.id
        )
        
        expected_str = f"struser@{self.client_instance.id}@{self.client_instance.id}"
        self.assertEqual(str(tenant_user), expected_str)
    
    def test_tenant_user_unique_constraint(self):
        """Test that usernames must be unique within a tenant."""
        # Create tenant user
        TenantUser.objects.create_user(
            username='uniqueuser',
            email='uniqueuser@example.com',
            password='testpass123',
            tenant_id=self.client_instance.id
        )
        
        # Try to create another tenant user with the same username in the same tenant
        with self.assertRaises(Exception):  # Should raise IntegrityError
            TenantUser.objects.create_user(
                username='uniqueuser',
                email='uniqueuser2@example.com',
                password='testpass123',
                tenant_id=self.client_instance.id
            )
    
    def test_tenant_user_can_have_same_username_different_tenants(self):
        """Test that users can have the same username in different tenants."""
        # Create a second tenant
        client_2 = Client.objects.create(
            name='Second Client',
            paid_until='2024-12-31',
            on_trial=False,
            schema_name='second_client'
        )
        
        # Create users with the same username in different tenants
        user_1 = TenantUser.objects.create_user(
            username='sameuser',
            email='sameuser1@example.com',
            password='testpass123',
            tenant_id=self.client_instance.id
        )
        
        user_2 = TenantUser.objects.create_user(
            username='sameuser',
            email='sameuser2@example.com',
            password='testpass123',
            tenant_id=client_2.id
        )
        
        # The usernames get modified to include tenant_id
        self.assertEqual(user_1.username, f"sameuser@{self.client_instance.id}")
        self.assertEqual(user_2.username, f"sameuser@{client_2.id}")
        self.assertNotEqual(user_1.tenant_id, user_2.tenant_id)


class TenantRoleModelTest(BaseTestCase):
    """Test cases for the TenantRole model."""
    
    def test_tenant_role_creation(self):
        """Test that a tenant role can be created successfully."""
        role = TenantRole.objects.create(
            name='Manager',
            tenant_id=self.client_instance.id,
            description='Manager role with elevated permissions'
        )
        
        self.assertEqual(role.name, 'Manager')
        self.assertEqual(role.tenant_id, self.client_instance.id)
        self.assertEqual(role.description, 'Manager role with elevated permissions')
    
    def test_tenant_role_str_representation(self):
        """Test the string representation of a tenant role."""
        role = TenantRole.objects.create(
            name='Manager',
            tenant_id=self.client_instance.id,
            description='Manager role'
        )
        
        expected_str = f"Manager (Tenant ID: {self.client_instance.id})"
        self.assertEqual(str(role), expected_str)
    
    def test_tenant_role_unique_constraint(self):
        """Test that role names must be unique within a tenant."""
        TenantRole.objects.create(
            name='Unique Role',
            tenant_id=self.client_instance.id,
            description='A unique role'
        )
        
        # Try to create another role with the same name in the same tenant
        with self.assertRaises(Exception):  # Should raise IntegrityError
            TenantRole.objects.create(
                name='Unique Role',
                tenant_id=self.client_instance.id,
                description='Another unique role'
            )
    
    def test_tenant_role_can_have_same_name_different_tenants(self):
        """Test that roles can have the same name in different tenants."""
        # Create a second tenant
        client_2 = Client.objects.create(
            name='Second Client',
            paid_until='2024-12-31',
            on_trial=False,
            schema_name='second_client'
        )
        
        # Create roles with the same name in different tenants
        role_1 = TenantRole.objects.create(
            name='Same Role Name',
            tenant_id=self.client_instance.id,
            description='Role in first tenant'
        )
        
        role_2 = TenantRole.objects.create(
            name='Same Role Name',
            tenant_id=client_2.id,
            description='Role in second tenant'
        )
        
        self.assertEqual(role_1.name, role_2.name)
        self.assertNotEqual(role_1.tenant_id, role_2.tenant_id)


class ModelFactoryTest(BaseTestCase):
    """Test cases for model factories."""
    
    def test_user_factory(self):
        """Test that UserFactory creates valid users."""
        # Create a client first for the factory to reference
        client = ClientFactory()
        user = UserFactory(tenant_id=client.id)
        
        self.assertIsNotNone(user.username)
        self.assertIsNotNone(user.email)
        self.assertTrue(user.check_password('testpass123'))
        self.assertTrue(user.is_active)
        self.assertEqual(user.tenant_id, client.id)
    
    def test_client_factory(self):
        """Test that ClientFactory creates valid clients."""
        client = ClientFactory()
        
        self.assertIsNotNone(client.name)
        self.assertIsNotNone(client.schema_name)
        self.assertIsInstance(client.paid_until, date)
        self.assertIsInstance(client.on_trial, bool)
    
    def test_tenant_role_factory(self):
        """Test that TenantRoleFactory creates valid tenant roles."""
        # Create a client first for the factory to reference
        client = ClientFactory()
        role = TenantRoleFactory(tenant_id=client.id)
        
        self.assertIsNotNone(role.name)
        self.assertEqual(role.tenant_id, client.id)
        self.assertIsNotNone(role.description)
    
    def test_factory_relationships(self):
        """Test that factories create proper relationships."""
        client = ClientFactory()
        user = UserFactory(tenant_id=client.id)
        role = TenantRoleFactory(tenant_id=client.id)
        
        # Test that the user and role belong to the same tenant
        self.assertEqual(user.tenant_id, role.tenant_id)
        self.assertEqual(user.tenant_id, client.id) 