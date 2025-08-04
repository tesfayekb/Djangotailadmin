# Phase 3: JWT Authentication
## Essential JWT Authentication Setup for Multi-Tenancy

### Overview

This document provides essential JWT authentication examples for Phase 3, optimized for AI context limits.

**📚 Related Documentation:**
- `drf_authentication.md` - DRF authentication setup
- `allauth_config.md` - Django Allauth configuration
- `social_auth.md` - Social authentication
- `validation.md` - Validation scripts

### **1. JWT Settings Configuration**

#### **Base JWT Settings**
```python
# backend/core/settings/base.py
import os
from pathlib import Path
from decouple import config
from datetime import timedelta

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
    'rest_framework',
    'rest_framework.authtoken',
    'rest_framework_simplejwt',
    'corsheaders',
    'guardian',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'tenants',
    'superadmin',
]

# REST Framework Configuration
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# JWT Configuration
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'VERIFYING_KEY': None,
    'AUDIENCE': None,
    'ISSUER': None,
    'JWK_URL': None,
    'LEEWAY': 0,
    
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    'USER_AUTHENTICATION_RULE': 'rest_framework_simplejwt.authentication.default_user_authentication_rule',
    
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
    'TOKEN_USER_CLASS': 'rest_framework_simplejwt.models.TokenUser',
    
    'JTI_CLAIM': 'jti',
    
    'SLIDING_TOKEN_REFRESH_EXP_CLAIM': 'refresh_exp',
    'SLIDING_TOKEN_LIFETIME': timedelta(minutes=5),
    'SLIDING_TOKEN_REFRESH_LIFETIME': timedelta(days=1),
    
    'TOKEN_OBTAIN_SERIALIZER': 'tenants.serializers.CustomTokenObtainPairSerializer',
    'TOKEN_REFRESH_SERIALIZER': 'rest_framework_simplejwt.serializers.TokenRefreshSerializer',
    'TOKEN_VERIFY_SERIALIZER': 'rest_framework_simplejwt.serializers.TokenVerifySerializer',
    'TOKEN_BLACKLIST_SERIALIZER': 'rest_framework_simplejwt.serializers.TokenBlacklistSerializer',
    'SLIDING_TOKEN_OBTAIN_SERIALIZER': 'rest_framework_simplejwt.serializers.TokenObtainSlidingSerializer',
    'SLIDING_TOKEN_REFRESH_SERIALIZER': 'rest_framework_simplejwt.serializers.TokenRefreshSlidingSerializer',
}

# Authentication Backends
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
    'guardian.backends.ObjectPermissionBackend',
]

# Custom User Model
AUTH_USER_MODEL = 'tenants.TenantUser'
```

#### **Development JWT Settings**
```python
# backend/core/settings/development.py
from .base import *

DEBUG = True

# JWT development settings
SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'] = timedelta(hours=24)  # Longer tokens for development
SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'] = timedelta(days=7)

# CORS settings for development
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = True  # Only for development
```

### **2. Custom JWT Serializers**

#### **Custom Token Serializers**
```python
# backend/tenants/serializers.py
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import TenantUser

User = get_user_model()

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom token serializer with tenant context.
    """
    
    def validate(self, attrs):
        """Validate credentials and add custom claims."""
        data = super().validate(attrs)
        
        # Add custom claims
        data['user_id'] = self.user.id
        data['username'] = self.user.username
        data['email'] = self.user.email
        data['first_name'] = self.user.first_name
        data['last_name'] = self.user.last_name
        data['is_tenant_admin'] = self.user.is_tenant_admin
        data['is_superuser'] = self.user.is_superuser
        
        # Add tenant information
        if hasattr(self.user, 'tenant') and self.user.tenant:
            data['tenant_id'] = self.user.tenant.id
            data['tenant_name'] = self.user.tenant.name
            data['tenant_schema'] = self.user.tenant.schema_name
        
        return data
    
    @classmethod
    def get_token(cls, user):
        """Get token with custom claims."""
        token = super().get_token(user)
        
        # Add custom claims
        token['user_id'] = user.id
        token['username'] = user.username
        token['email'] = user.email
        token['first_name'] = user.first_name
        token['last_name'] = user.last_name
        token['is_tenant_admin'] = user.is_tenant_admin
        token['is_superuser'] = user.is_superuser
        
        # Add tenant information
        if hasattr(user, 'tenant') and user.tenant:
            token['tenant_id'] = user.tenant.id
            token['tenant_name'] = user.tenant.name
            token['tenant_schema'] = user.tenant.schema_name
        
        return token

class CustomTokenRefreshSerializer(TokenObtainPairSerializer):
    """
    Custom token refresh serializer.
    """
    
    def validate(self, attrs):
        """Validate refresh token."""
        data = super().validate(attrs)
        
        # Add user information to refresh response
        data['user_id'] = self.user.id
        data['username'] = self.user.username
        data['email'] = self.user.email
        
        return data

class JWTSignupSerializer(serializers.ModelSerializer):
    """
    Serializer for JWT-based user registration.
    """
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    tokens = serializers.SerializerMethodField()
    
    class Meta:
        model = TenantUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'phone_number', 'department', 'employee_id', 'job_title',
            'password', 'password_confirm', 'tokens'
        ]
        read_only_fields = ['id', 'tokens']
    
    def validate(self, attrs):
        """Validate password confirmation."""
        password = attrs.get('password')
        password_confirm = attrs.get('password_confirm')
        
        if password and password_confirm and password != password_confirm:
            raise serializers.ValidationError("Passwords don't match")
        
        return attrs
    
    def create(self, validated_data):
        """Create user and generate tokens."""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = TenantUser.objects.create(**validated_data)
        user.set_password(password)
        user.save()
        
        return user
    
    def get_tokens(self, obj):
        """Get JWT tokens for user."""
        refresh = RefreshToken.for_user(obj)
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }
```

### **3. JWT Views**

#### **JWT Authentication Views**
```python
# backend/tenants/views.py
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .serializers import (
    CustomTokenObtainPairSerializer, 
    CustomTokenRefreshSerializer,
    JWTSignupSerializer,
    UserSerializer
)

class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom JWT token obtain view.
    """
    serializer_class = CustomTokenObtainPairSerializer

class CustomTokenRefreshView(TokenRefreshView):
    """
    Custom JWT token refresh view.
    """
    serializer_class = CustomTokenRefreshSerializer

@api_view(['POST'])
@permission_classes([AllowAny])
def jwt_login_view(request):
    """JWT login endpoint."""
    username = request.data.get('username')
    password = request.data.get('password')
    
    if not username or not password:
        return Response({
            'error': 'Username and password are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    user = authenticate(username=username, password=password)
    
    if user and user.is_active:
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': UserSerializer(user).data,
            'message': 'Login successful'
        })
    else:
        return Response({
            'error': 'Invalid credentials or inactive account'
        }, status=status.HTTP_401_UNAUTHORIZED)

@api_view(['POST'])
@permission_classes([AllowAny])
def jwt_signup_view(request):
    """JWT signup endpoint."""
    serializer = JWTSignupSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.save()
        
        return Response({
            'user': UserSerializer(user).data,
            'tokens': serializer.get_tokens(user),
            'message': 'Registration successful'
        }, status=status.HTTP_201_CREATED)
    else:
        return Response({
            'error': 'Invalid data',
            'details': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def jwt_logout_view(request):
    """JWT logout endpoint."""
    try:
        refresh_token = request.data.get('refresh_token')
        if refresh_token:
            token = RefreshToken(refresh_token)
            token.blacklist()
        
        return Response({
            'message': 'Logged out successfully'
        })
    except Exception as e:
        return Response({
            'error': 'Invalid refresh token'
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def jwt_refresh_view(request):
    """JWT refresh endpoint."""
    try:
        refresh_token = request.data.get('refresh_token')
        if not refresh_token:
            return Response({
                'error': 'Refresh token is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        token = RefreshToken(refresh_token)
        
        return Response({
            'access': str(token.access_token),
            'refresh': str(token),
        })
    except Exception as e:
        return Response({
            'error': 'Invalid refresh token'
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def jwt_profile_view(request):
    """Get user profile with JWT."""
    return Response({
        'user': UserSerializer(request.user).data
    })
```

### **4. Custom JWT Authentication**

#### **Tenant-Aware JWT Authentication**
```python
# backend/tenants/authentication.py
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.contrib.auth import get_user_model

User = get_user_model()

class TenantJWTAuthentication(JWTAuthentication):
    """
    Custom JWT authentication with tenant validation.
    """
    
    def authenticate(self, request):
        """Authenticate with tenant validation."""
        header = self.get_header(request)
        if header is None:
            return None
        
        raw_token = self.get_raw_token(header)
        if raw_token is None:
            return None
        
        validated_token = self.get_validated_token(raw_token)
        
        user = self.get_user(validated_token)
        
        # Check if user is active
        if not user.is_active:
            raise AuthenticationFailed('User account is disabled.')
        
        # Check tenant context
        if hasattr(request, 'tenant') and request.tenant:
            if not hasattr(user, 'tenant') or user.tenant != request.tenant:
                raise AuthenticationFailed('User does not belong to this tenant.')
        
        return (user, validated_token)
    
    def get_user(self, validated_token):
        """Get user from token with tenant validation."""
        user = super().get_user(validated_token)
        
        # Additional tenant validation can be added here
        return user

class JWTTokenAuthentication(JWTAuthentication):
    """
    JWT token authentication for API endpoints.
    """
    
    def authenticate(self, request):
        """Authenticate JWT token."""
        header = self.get_header(request)
        if header is None:
            return None
        
        raw_token = self.get_raw_token(header)
        if raw_token is None:
            return None
        
        validated_token = self.get_validated_token(raw_token)
        
        user = self.get_user(validated_token)
        
        return (user, validated_token)
```

### **5. JWT URL Configuration**

#### **JWT URLs**
```python
# backend/tenants/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    TokenBlacklistView,
)
from . import views

# API router for tenant endpoints
router = DefaultRouter()
router.register(r'users', views.TenantUserViewSet, basename='tenant-user')
router.register(r'roles', views.TenantRoleViewSet, basename='tenant-role')

urlpatterns = [
    # JWT authentication endpoints
    path('auth/jwt/login/', views.jwt_login_view, name='jwt_login'),
    path('auth/jwt/signup/', views.jwt_signup_view, name='jwt_signup'),
    path('auth/jwt/logout/', views.jwt_logout_view, name='jwt_logout'),
    path('auth/jwt/refresh/', views.jwt_refresh_view, name='jwt_refresh'),
    path('auth/jwt/profile/', views.jwt_profile_view, name='jwt_profile'),
    
    # Standard JWT endpoints
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('auth/token/blacklist/', TokenBlacklistView.as_view(), name='token_blacklist'),
    
    # Custom JWT endpoints
    path('auth/custom/token/', views.CustomTokenObtainPairView.as_view(), name='custom_token_obtain_pair'),
    path('auth/custom/token/refresh/', views.CustomTokenRefreshView.as_view(), name='custom_token_refresh'),
    
    # API endpoints
    path('api/', include(router.urls)),
]
```

### **6. JWT Middleware**

#### **JWT Token Middleware**
```python
# backend/tenants/middleware.py
from django.utils.deprecation import MiddlewareMixin
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from django.contrib.auth import get_user_model

User = get_user_model()

class JWTMiddleware(MiddlewareMixin):
    """
    Middleware to handle JWT tokens in requests.
    """
    
    def process_request(self, request):
        """Process JWT token in request."""
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        
        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            
            try:
                # Validate token
                access_token = AccessToken(token)
                
                # Get user from token
                user_id = access_token['user_id']
                user = User.objects.get(id=user_id)
                
                # Set user in request
                request.user = user
                
                # Add token claims to request
                request.token_claims = access_token.payload
                
            except (InvalidToken, TokenError, User.DoesNotExist):
                # Invalid token, continue without user
                pass
    
    def process_response(self, request, response):
        """Process response with JWT headers."""
        # Add JWT headers if needed
        if hasattr(request, 'token_claims'):
            response['X-JWT-User-ID'] = request.token_claims.get('user_id', '')
            response['X-JWT-Tenant-ID'] = request.token_claims.get('tenant_id', '')
        
        return response
```

### **7. JWT Testing**

#### **JWT Authentication Tests**
```python
# backend/testing/tests/test_jwt.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from tenants.models import Client, Domain

User = get_user_model()

class JWTTests(TestCase):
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
        
        # Create API client
        self.client = APIClient()
    
    def test_jwt_login(self):
        """Test JWT login."""
        response = self.client.post('/api/auth/jwt/login/', {
            'username': 'testuser@1',
            'password': 'testpass123'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertIn('user', response.data)
    
    def test_jwt_signup(self):
        """Test JWT signup."""
        response = self.client.post('/api/auth/jwt/signup/', {
            'username': 'newuser@1',
            'email': 'newuser@example.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123',
            'first_name': 'New',
            'last_name': 'User',
        })
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('tokens', response.data)
        self.assertIn('user', response.data)
    
    def test_jwt_refresh(self):
        """Test JWT refresh."""
        # Login first
        login_response = self.client.post('/api/auth/jwt/login/', {
            'username': 'testuser@1',
            'password': 'testpass123'
        })
        
        refresh_token = login_response.data['refresh']
        
        # Refresh token
        response = self.client.post('/api/auth/jwt/refresh/', {
            'refresh_token': refresh_token
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
    
    def test_jwt_logout(self):
        """Test JWT logout."""
        # Login first
        login_response = self.client.post('/api/auth/jwt/login/', {
            'username': 'testuser@1',
            'password': 'testpass123'
        })
        
        refresh_token = login_response.data['refresh']
        
        # Logout
        response = self.client.post('/api/auth/jwt/logout/', {
            'refresh_token': refresh_token
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_jwt_profile(self):
        """Test JWT profile endpoint."""
        # Get token
        refresh = RefreshToken.for_user(self.user)
        access_token = str(refresh.access_token)
        
        # Set authorization header
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        # Get profile
        response = self.client.get('/api/auth/jwt/profile/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['username'], 'testuser@1')
```

### **8. JWT Utilities**

#### **JWT Helper Functions**
```python
# backend/tenants/jwt_utils.py
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.conf import settings

User = get_user_model()

def create_jwt_tokens(user):
    """Create JWT tokens for user."""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }

def get_user_from_token(token):
    """Get user from JWT token."""
    try:
        access_token = RefreshToken(token).access_token
        user_id = access_token['user_id']
        return User.objects.get(id=user_id)
    except Exception:
        return None

def validate_tenant_token(token, tenant):
    """Validate JWT token for specific tenant."""
    try:
        access_token = RefreshToken(token).access_token
        user_id = access_token['user_id']
        user = User.objects.get(id=user_id)
        
        # Check if user belongs to tenant
        if hasattr(user, 'tenant') and user.tenant == tenant:
            return user
        return None
    except Exception:
        return None

def get_token_claims(token):
    """Get claims from JWT token."""
    try:
        access_token = RefreshToken(token).access_token
        return access_token.payload
    except Exception:
        return None
```

This focused file provides all essential JWT authentication for Phase 3 while maintaining compliance with our coding standards and documentation guidelines. 