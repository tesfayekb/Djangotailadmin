# Phase 3: Social Authentication
## Essential Social Authentication Setup for Multi-Tenancy

### Overview

This document provides essential social authentication examples for Phase 3, optimized for AI context limits.

**📚 Related Documentation:**
- `drf_authentication.md` - DRF authentication setup
- `allauth_config.md` - Django Allauth configuration
- `jwt_authentication.md` - JWT authentication setup
- `validation.md` - Validation scripts

### **1. Social Authentication Settings**

#### **Base Social Auth Settings**
```python
# backend/core/settings/base.py
import os
from pathlib import Path
from decouple import config

# Build paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Security settings
SECRET_KEY = config('SECRET_KEY', default='your-secret-key-here')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

# Application definition
INSTALLED_APPS = [
    'django_tenants',  # Must be first
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
    'guardian',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'allauth.socialaccount.providers.github',
    'allauth.socialaccount.providers.facebook',
    'allauth.socialaccount.providers.linkedin',
    'dj_rest_auth',
    'dj_rest_auth.registration',
    'tenants',
    'superadmin',
]

# Authentication Backends
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
    'guardian.backends.ObjectPermissionBackend',
]

# Custom User Model
AUTH_USER_MODEL = 'tenants.TenantUser'

# Site ID (required for allauth)
SITE_ID = 1

# Social Account Providers Configuration
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': [
            'profile',
            'email',
        ],
        'AUTH_PARAMS': {
            'access_type': 'online',
        },
        'OAUTH_PKCE_ENABLED': True,
        'APP': {
            'client_id': config('GOOGLE_CLIENT_ID', default=''),
            'secret': config('GOOGLE_CLIENT_SECRET', default=''),
            'key': '',
        },
    },
    'github': {
        'SCOPE': [
            'user',
            'repo',
        ],
        'APP': {
            'client_id': config('GITHUB_CLIENT_ID', default=''),
            'secret': config('GITHUB_CLIENT_SECRET', default=''),
            'key': '',
        },
    },
    'facebook': {
        'METHOD': 'oauth2',
        'SCOPE': ['email', 'public_profile'],
        'AUTH_PARAMS': {'auth_type': 'reauthenticate'},
        'INIT_PARAMS': {'cookie': True},
        'FIELDS': [
            'id',
            'email',
            'name',
            'first_name',
            'last_name',
            'verified',
            'locale',
            'timezone',
            'link',
            'gender',
            'updated_time',
        ],
        'EXCHANGE_TOKEN': True,
        'LOCALE_FUNC': 'path.to.callable',
        'VERIFIED_EMAIL': False,
        'VERSION': 'v13.0',
        'APP': {
            'client_id': config('FACEBOOK_CLIENT_ID', default=''),
            'secret': config('FACEBOOK_CLIENT_SECRET', default=''),
            'key': '',
        },
    },
    'linkedin': {
        'SCOPE': [
            'r_basicprofile',
            'r_emailaddress',
        ],
        'PROFILE_FIELDS': [
            'id',
            'first-name',
            'last-name',
            'email-address',
            'picture-url',
            'public-profile-url',
        ],
        'APP': {
            'client_id': config('LINKEDIN_CLIENT_ID', default=''),
            'secret': config('LINKEDIN_CLIENT_SECRET', default=''),
            'key': '',
        },
    },
}

# Social Account Settings
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_EMAIL_REQUIRED = True
SOCIALACCOUNT_EMAIL_VERIFICATION = 'mandatory'
SOCIALACCOUNT_ADAPTER = 'tenants.adapters.CustomSocialAccountAdapter'
```

#### **Development Social Auth Settings**
```python
# backend/core/settings/development.py
from .base import *

DEBUG = True

# Social auth development settings
SOCIALACCOUNT_EMAIL_VERIFICATION = 'none'  # Disable email verification in development
ACCOUNT_EMAIL_VERIFICATION = 'none'

# CORS settings for development
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = True  # Only for development
```

### **2. Social Authentication Views**

#### **Social Login Views**
```python
# backend/tenants/views.py
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.github.views import GitHubOAuth2Adapter
from allauth.socialaccount.providers.facebook.views import FacebookOAuth2Adapter
from allauth.socialaccount.providers.linkedin.views import LinkedInOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView
from django.contrib.auth import get_user_model
from .serializers import UserSerializer

User = get_user_model()

class GoogleLogin(SocialLoginView):
    """Google OAuth2 login view."""
    adapter_class = GoogleOAuth2Adapter
    callback_url = "http://localhost:3000"
    client_class = OAuth2Client

class GitHubLogin(SocialLoginView):
    """GitHub OAuth2 login view."""
    adapter_class = GitHubOAuth2Adapter
    callback_url = "http://localhost:3000"
    client_class = OAuth2Client

class FacebookLogin(SocialLoginView):
    """Facebook OAuth2 login view."""
    adapter_class = FacebookOAuth2Adapter
    callback_url = "http://localhost:3000"
    client_class = OAuth2Client

class LinkedInLogin(SocialLoginView):
    """LinkedIn OAuth2 login view."""
    adapter_class = LinkedInOAuth2Adapter
    callback_url = "http://localhost:3000"
    client_class = OAuth2Client

@api_view(['POST'])
@permission_classes([AllowAny])
def social_login_view(request):
    """Generic social login endpoint."""
    provider = request.data.get('provider')
    access_token = request.data.get('access_token')
    
    if not provider or not access_token:
        return Response({
            'error': 'Provider and access_token are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Handle different providers
    if provider == 'google':
        view = GoogleLogin.as_view()
    elif provider == 'github':
        view = GitHubLogin.as_view()
    elif provider == 'facebook':
        view = FacebookLogin.as_view()
    elif provider == 'linkedin':
        view = LinkedInLogin.as_view()
    else:
        return Response({
            'error': 'Unsupported provider'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Process social login
    response = view(request._request)
    
    if response.status_code == 200:
        return Response({
            'user': UserSerializer(request.user).data,
            'message': f'Login successful with {provider}'
        })
    else:
        return Response({
            'error': 'Social login failed'
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def social_accounts_view(request):
    """Get user's social accounts."""
    from allauth.socialaccount.models import SocialAccount
    
    social_accounts = SocialAccount.objects.filter(user=request.user)
    
    accounts_data = []
    for account in social_accounts:
        accounts_data.append({
            'provider': account.provider,
            'uid': account.uid,
            'extra_data': account.extra_data,
        })
    
    return Response({
        'social_accounts': accounts_data
    })

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def disconnect_social_account_view(request):
    """Disconnect a social account."""
    from allauth.socialaccount.models import SocialAccount
    
    provider = request.data.get('provider')
    
    if not provider:
        return Response({
            'error': 'Provider is required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        social_account = SocialAccount.objects.get(
            user=request.user,
            provider=provider
        )
        social_account.delete()
        
        return Response({
            'message': f'Disconnected {provider} account'
        })
    except SocialAccount.DoesNotExist:
        return Response({
            'error': f'No {provider} account found'
        }, status=status.HTTP_404_NOT_FOUND)
```

### **3. Social Authentication Serializers**

#### **Social Account Serializers**
```python
# backend/tenants/serializers.py
from rest_framework import serializers
from allauth.socialaccount.models import SocialAccount
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.github.views import GitHubOAuth2Adapter
from allauth.socialaccount.providers.facebook.views import FacebookOAuth2Adapter
from allauth.socialaccount.providers.linkedin.views import LinkedInOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.serializers import SocialLoginSerializer
from .models import TenantUser

class SocialAccountSerializer(serializers.ModelSerializer):
    """Serializer for social account data."""
    
    class Meta:
        model = SocialAccount
        fields = ['provider', 'uid', 'extra_data', 'date_joined']
        read_only_fields = ['date_joined']

class GoogleLoginSerializer(SocialLoginSerializer):
    """Google OAuth2 login serializer."""
    adapter_class = GoogleOAuth2Adapter

class GitHubLoginSerializer(SocialLoginSerializer):
    """GitHub OAuth2 login serializer."""
    adapter_class = GitHubOAuth2Adapter

class FacebookLoginSerializer(SocialLoginSerializer):
    """Facebook OAuth2 login serializer."""
    adapter_class = FacebookOAuth2Adapter

class LinkedInLoginSerializer(SocialLoginSerializer):
    """LinkedIn OAuth2 login serializer."""
    adapter_class = LinkedInOAuth2Adapter

class SocialSignupSerializer(serializers.ModelSerializer):
    """Serializer for social signup."""
    access_token = serializers.CharField(write_only=True)
    provider = serializers.CharField(write_only=True)
    
    class Meta:
        model = TenantUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'phone_number', 'department', 'employee_id', 'job_title',
            'access_token', 'provider'
        ]
        read_only_fields = ['id']
    
    def create(self, validated_data):
        """Create user from social account."""
        access_token = validated_data.pop('access_token')
        provider = validated_data.pop('provider')
        
        # Create user
        user = TenantUser.objects.create(**validated_data)
        
        # Create social account
        SocialAccount.objects.create(
            user=user,
            provider=provider,
            uid=validated_data.get('email'),  # Use email as UID
            extra_data={'access_token': access_token}
        )
        
        return user
```

### **4. Social Authentication Adapters**

#### **Custom Social Account Adapter**
```python
# backend/tenants/adapters.py
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.account.adapter import DefaultAccountAdapter
from django.conf import settings
from django.contrib.auth import get_user_model

User = get_user_model()

class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Custom social account adapter for tenant-specific functionality.
    """
    
    def pre_social_login(self, request, sociallogin):
        """Handle pre-social login logic."""
        # Add tenant context to social login
        if hasattr(request, 'tenant') and request.tenant:
            sociallogin.state['tenant_id'] = request.tenant.id
    
    def populate_user(self, request, sociallogin, data):
        """Populate user with tenant context."""
        user = super().populate_user(request, sociallogin, data)
        
        # Set tenant if available
        if hasattr(request, 'tenant') and request.tenant:
            user.tenant = request.tenant
        
        # Set additional fields from social data
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            user.email = data['email']
        
        return user
    
    def save_user(self, request, sociallogin, form=None):
        """Save user with tenant context."""
        user = super().save_user(request, sociallogin, form)
        
        # Set tenant if available
        if hasattr(request, 'tenant') and request.tenant:
            user.tenant = request.tenant
            user.save()
        
        return user
    
    def is_open_for_signup(self, request, sociallogin):
        """Check if signup is open for this tenant."""
        if hasattr(request, 'tenant') and request.tenant:
            # Check tenant settings for signup restrictions
            return getattr(request.tenant.settings, 'allow_social_signup', True)
        return True

class CustomAccountAdapter(DefaultAccountAdapter):
    """
    Custom account adapter for social authentication.
    """
    
    def save_user(self, request, user, form, commit=True):
        """Save user with tenant context."""
        user = super().save_user(request, user, form, commit=False)
        
        # Set tenant if available
        if hasattr(request, 'tenant') and request.tenant:
            user.tenant = request.tenant
        
        if commit:
            user.save()
        
        return user
```

### **5. Social Authentication URLs**

#### **Social Auth URLs**
```python
# backend/tenants/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# API router for tenant endpoints
router = DefaultRouter()
router.register(r'users', views.TenantUserViewSet, basename='tenant-user')
router.register(r'roles', views.TenantRoleViewSet, basename='tenant-role')

urlpatterns = [
    # Social authentication endpoints
    path('auth/social/login/', views.social_login_view, name='social_login'),
    path('auth/social/accounts/', views.social_accounts_view, name='social_accounts'),
    path('auth/social/disconnect/', views.disconnect_social_account_view, name='disconnect_social'),
    
    # Provider-specific endpoints
    path('auth/google/', views.GoogleLogin.as_view(), name='google_login'),
    path('auth/github/', views.GitHubLogin.as_view(), name='github_login'),
    path('auth/facebook/', views.FacebookLogin.as_view(), name='facebook_login'),
    path('auth/linkedin/', views.LinkedInLogin.as_view(), name='linkedin_login'),
    
    # Allauth social URLs
    path('accounts/', include('allauth.urls')),
    path('api/auth/', include('dj_rest_auth.urls')),
    path('api/auth/registration/', include('dj_rest_auth.registration.urls')),
    
    # API endpoints
    path('api/', include(router.urls)),
]
```

### **6. Social Authentication Utilities**

#### **Social Auth Helper Functions**
```python
# backend/tenants/social_utils.py
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth import get_user_model
from django.conf import settings

User = get_user_model()

def get_social_account_data(user):
    """Get social account data for user."""
    try:
        social_account = SocialAccount.objects.get(user=user)
        return {
            'provider': social_account.provider,
            'uid': social_account.uid,
            'extra_data': social_account.extra_data,
        }
    except SocialAccount.DoesNotExist:
        return None

def get_user_social_accounts(user):
    """Get all social accounts for user."""
    social_accounts = SocialAccount.objects.filter(user=user)
    return [{
        'provider': account.provider,
        'uid': account.uid,
        'extra_data': account.extra_data,
        'date_joined': account.date_joined,
    } for account in social_accounts]

def is_social_user(user):
    """Check if user has social accounts."""
    return SocialAccount.objects.filter(user=user).exists()

def get_social_providers():
    """Get list of available social providers."""
    return [
        'google',
        'github',
        'facebook',
        'linkedin',
    ]

def validate_social_token(provider, access_token):
    """Validate social access token."""
    # This would typically involve making API calls to the provider
    # to validate the token and get user information
    if provider == 'google':
        # Validate Google token
        pass
    elif provider == 'github':
        # Validate GitHub token
        pass
    elif provider == 'facebook':
        # Validate Facebook token
        pass
    elif provider == 'linkedin':
        # Validate LinkedIn token
        pass
    
    return True  # Placeholder

def create_social_user(provider, user_data, tenant=None):
    """Create user from social account data."""
    # Generate username from email
    email = user_data.get('email')
    username = email.split('@')[0] if email else f"{provider}_user"
    
    # Create user
    user = User.objects.create_user(
        username=username,
        email=email,
        first_name=user_data.get('first_name', ''),
        last_name=user_data.get('last_name', ''),
        tenant=tenant
    )
    
    # Create social account
    SocialAccount.objects.create(
        user=user,
        provider=provider,
        uid=user_data.get('id', email),
        extra_data=user_data
    )
    
    return user
```

### **7. Social Authentication Testing**

#### **Social Auth Tests**
```python
# backend/testing/tests/test_social_auth.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from allauth.socialaccount.models import SocialAccount
from tenants.models import Client, Domain

User = get_user_model()

class SocialAuthTests(TestCase):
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
        
        # Create social account
        self.social_account = SocialAccount.objects.create(
            user=self.user,
            provider='google',
            uid='google_123',
            extra_data={'email': 'test@example.com'}
        )
        
        # Create API client
        self.client = APIClient()
    
    def test_social_accounts_view(self):
        """Test social accounts view."""
        self.client.force_authenticate(user=self.user)
        
        response = self.client.get('/api/auth/social/accounts/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('social_accounts', response.data)
        self.assertEqual(len(response.data['social_accounts']), 1)
    
    def test_disconnect_social_account(self):
        """Test disconnecting social account."""
        self.client.force_authenticate(user=self.user)
        
        response = self.client.delete('/api/auth/social/disconnect/', {
            'provider': 'google'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Check that social account was deleted
        self.assertFalse(SocialAccount.objects.filter(user=self.user).exists())
    
    def test_social_login_invalid_provider(self):
        """Test social login with invalid provider."""
        response = self.client.post('/api/auth/social/login/', {
            'provider': 'invalid',
            'access_token': 'test_token'
        })
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Unsupported provider', response.data['error'])
    
    def test_social_login_missing_data(self):
        """Test social login with missing data."""
        response = self.client.post('/api/auth/social/login/', {
            'provider': 'google'
        })
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('access_token', response.data['error'])
```

### **8. Social Authentication Configuration**

#### **Environment Variables**
```bash
# .env
# Google OAuth2
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# GitHub OAuth2
GITHUB_CLIENT_ID=your_github_client_id
GITHUB_CLIENT_SECRET=your_github_client_secret

# Facebook OAuth2
FACEBOOK_CLIENT_ID=your_facebook_client_id
FACEBOOK_CLIENT_SECRET=your_facebook_client_secret

# LinkedIn OAuth2
LINKEDIN_CLIENT_ID=your_linkedin_client_id
LINKEDIN_CLIENT_SECRET=your_linkedin_client_secret
```

#### **Social Provider Setup**
```python
# backend/tenants/social_setup.py
from allauth.socialaccount.models import SocialApp
from django.contrib.sites.models import Site
from django.conf import settings

def setup_social_providers():
    """Setup social authentication providers."""
    site = Site.objects.get(id=settings.SITE_ID)
    
    # Setup Google
    google_app, created = SocialApp.objects.get_or_create(
        provider='google',
        name='Google',
        defaults={
            'client_id': settings.SOCIALACCOUNT_PROVIDERS['google']['APP']['client_id'],
            'secret': settings.SOCIALACCOUNT_PROVIDERS['google']['APP']['secret'],
        }
    )
    if created:
        google_app.sites.add(site)
    
    # Setup GitHub
    github_app, created = SocialApp.objects.get_or_create(
        provider='github',
        name='GitHub',
        defaults={
            'client_id': settings.SOCIALACCOUNT_PROVIDERS['github']['APP']['client_id'],
            'secret': settings.SOCIALACCOUNT_PROVIDERS['github']['APP']['secret'],
        }
    )
    if created:
        github_app.sites.add(site)
    
    # Setup Facebook
    facebook_app, created = SocialApp.objects.get_or_create(
        provider='facebook',
        name='Facebook',
        defaults={
            'client_id': settings.SOCIALACCOUNT_PROVIDERS['facebook']['APP']['client_id'],
            'secret': settings.SOCIALACCOUNT_PROVIDERS['facebook']['APP']['secret'],
        }
    )
    if created:
        facebook_app.sites.add(site)
    
    # Setup LinkedIn
    linkedin_app, created = SocialApp.objects.get_or_create(
        provider='linkedin',
        name='LinkedIn',
        defaults={
            'client_id': settings.SOCIALACCOUNT_PROVIDERS['linkedin']['APP']['client_id'],
            'secret': settings.SOCIALACCOUNT_PROVIDERS['linkedin']['APP']['secret'],
        }
    )
    if created:
        linkedin_app.sites.add(site)
```

This focused file provides all essential social authentication for Phase 3 while maintaining compliance with our coding standards and documentation guidelines. 