"""
Tests for Multi-Tenant Authentication System
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework.authtoken.models import Token
from .models import Client, Domain

User = get_user_model()


class AuthenticationTestCase(APITestCase):
    """Test cases for authentication endpoints"""
    
    def setUp(self):
        """Set up test data"""
        # Create a test tenant
        self.tenant = Client.objects.create(
            name='Test Company',
            paid_until='2025-12-31',
            on_trial=True
        )
        
        # Create a test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            tenant=self.tenant
        )
        
        # Create a token for the user
        self.token = Token.objects.create(user=self.user)
    
    def test_user_login(self):
        """Test user login endpoint"""
        from django_tenants.utils import schema_context
        
        # Run the test in public schema context
        with schema_context('public'):
            url = reverse('user_login')
            data = {
                'username': 'testuser',
                'password': 'testpass123'
            }
            
            response = self.client.post(url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertIn('token', response.data)
            self.assertIn('user', response.data)
    
    def test_user_registration(self):
        """Test user registration endpoint"""
        from django_tenants.utils import schema_context
        
        with schema_context('public'):
            url = reverse('user_register')
            data = {
                'username': 'newuser',
                'email': 'newuser@example.com',
                'password': 'newpass123',
                'password_confirm': 'newpass123',
                'first_name': 'New',
                'last_name': 'User',
                'company_name': 'New Company'
            }
            
            response = self.client.post(url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertIn('token', response.data)
            self.assertIn('user', response.data)
    
    def test_user_logout(self):
        """Test user logout endpoint"""
        from django_tenants.utils import schema_context
        
        with schema_context('public'):
            self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')
            url = reverse('user_logout')
            
            response = self.client.post(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_user_profile(self):
        """Test user profile endpoint"""
        from django_tenants.utils import schema_context
        
        with schema_context('public'):
            self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')
            url = reverse('user_profile')
            
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data['username'], 'testuser')
    
    def test_password_change(self):
        """Test password change endpoint"""
        from django_tenants.utils import schema_context
        
        with schema_context('public'):
            self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')
            url = reverse('password_change')
            data = {
                'old_password': 'testpass123',
                'new_password': 'newpass123',
                'new_password_confirm': 'newpass123'
            }
            
            response = self.client.post(url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_check_email_availability(self):
        """Test email availability check"""
        from django_tenants.utils import schema_context
        
        with schema_context('public'):
            url = reverse('check_email')
            data = {'email': 'nonexistent@example.com'}
            
            response = self.client.post(url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertTrue(response.data['available'])
    
    def test_check_username_availability(self):
        """Test username availability check"""
        from django_tenants.utils import schema_context
        
        with schema_context('public'):
            url = reverse('check_username')
            data = {'username': 'nonexistent'}
            
            response = self.client.post(url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertTrue(response.data['available'])


class TenantUserModelTestCase(TestCase):
    """Test cases for TenantUser model"""
    
    def setUp(self):
        """Set up test data"""
        self.tenant = Client.objects.create(
            name='Test Company',
            paid_until='2025-12-31',
            on_trial=True
        )
    
    def test_user_creation(self):
        """Test user creation with tenant"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            tenant=self.tenant
        )
        
        self.assertEqual(user.tenant, self.tenant)
        self.assertFalse(user.is_tenant_admin)
    
    def test_user_creation_without_tenant(self):
        """Test user creation without tenant (for anonymous users)"""
        user = User.objects.create_user(
            username='anonymous',
            email='anonymous@example.com',
            password='testpass123'
        )
        
        self.assertIsNone(user.tenant)
    
    def test_user_string_representation(self):
        """Test user string representation"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            tenant=self.tenant
        )
        
        self.assertEqual(str(user), f'testuser@{self.tenant.name}')
    
    def test_user_string_representation_no_tenant(self):
        """Test user string representation without tenant"""
        user = User.objects.create_user(
            username='anonymous',
            email='anonymous@example.com',
            password='testpass123'
        )
        
        self.assertEqual(str(user), 'anonymous')


class ClientModelTestCase(TestCase):
    """Test cases for Client model"""
    
    def test_client_creation(self):
        """Test client creation"""
        client = Client.objects.create(
            name='Test Company',
            paid_until='2025-12-31',
            on_trial=True
        )
        
        self.assertEqual(client.name, 'Test Company')
        self.assertTrue(client.on_trial)
        self.assertIsNotNone(client.schema_name)
    
    def test_client_string_representation(self):
        """Test client string representation"""
        client = Client.objects.create(
            name='Test Company',
            paid_until='2025-12-31',
            on_trial=True
        )
        
        self.assertEqual(str(client), 'Test Company')
