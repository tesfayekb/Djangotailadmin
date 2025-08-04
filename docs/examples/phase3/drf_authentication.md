# Phase 3: DRF Authentication
## Essential DRF Authentication Configuration

### Overview

This document provides essential DRF authentication examples for Phase 3, optimized for AI context limits.

**📚 Related Documentation:**
- `allauth_config.md` - Django Allauth configuration
- `jwt_authentication.md` - JWT authentication setup
- `social_auth.md` - Social authentication
- `validation.md` - Validation scripts
- `CODING_STANDARDS_PATTERNS.md` - Authentication standards

### **1. DRF Authentication Configuration**

#### **Base Settings Configuration**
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
    'rest_framework',
    'rest_framework.authtoken',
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
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
        'rest_framework.parsers.FormParser',
        'rest_framework.parsers.MultiPartParser',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
    },
    'DEFAULT_VERSIONING_CLASS': 'rest_framework.versioning.NamespaceVersioning',
    'DEFAULT_VERSION': 'v1',
    'ALLOWED_VERSIONS': ['v1'],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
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

#### **Development Settings**
```python
# backend/core/settings/development.py
from .base import *

DEBUG = True

# CORS settings for development
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = True  # Only for development

# REST Framework development settings
REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = [
    'rest_framework.renderers.JSONRenderer',
    'rest_framework.renderers.BrowsableAPIRenderer',
]

# Disable throttling in development
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'anon': '1000/hour',
    'user': '10000/hour',
}
```

### **2. Authentication Views**

#### **Login and Logout Views**
```python
# backend/tenants/views.py
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from .serializers import LoginSerializer, UserSerializer
from .models import TenantUser

@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def login_view(request):
    """User login endpoint."""
    serializer = LoginSerializer(data=request.data)
    
    if serializer.is_valid():
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        
        user = authenticate(username=username, password=password)
        
        if user and user.is_active:
            login(request, user)
            token, created = Token.objects.get_or_create(user=user)
            
            return Response({
                'token': token.key,
                'user': UserSerializer(user).data,
                'message': 'Login successful'
            })
        else:
            return Response({
                'error': 'Invalid credentials or inactive account'
            }, status=status.HTTP_401_UNAUTHORIZED)
    else:
        return Response({
            'error': 'Invalid data',
            'details': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """User logout endpoint."""
    try:
        # Delete the token
        request.user.auth_token.delete()
    except:
        pass  # Token might not exist
    
    logout(request)
    
    return Response({
        'message': 'Logged out successfully'
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_profile_view(request):
    """Get current user profile."""
    return Response({
        'user': UserSerializer(request.user).data
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password_view(request):
    """Change user password."""
    old_password = request.data.get('old_password')
    new_password = request.data.get('new_password')
    
    if not old_password or not new_password:
        return Response({
            'error': 'Both old and new passwords are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if not request.user.check_password(old_password):
        return Response({
            'error': 'Current password is incorrect'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    request.user.set_password(new_password)
    request.user.save()
    
    return Response({
        'message': 'Password changed successfully'
    })
```

#### **Registration Views**
```python
# backend/tenants/views.py (continued)
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def register_view(request):
    """User registration endpoint."""
    serializer = UserSerializer(data=request.data)
    
    if serializer.is_valid():
        try:
            # Validate password
            validate_password(serializer.validated_data['password'])
            
            # Create user
            user = serializer.save()
            
            # Create token
            token, created = Token.objects.get_or_create(user=user)
            
            # Auto-login
            login(request, user)
            
            return Response({
                'token': token.key,
                'user': UserSerializer(user).data,
                'message': 'Registration successful'
            }, status=status.HTTP_201_CREATED)
            
        except ValidationError as e:
            return Response({
                'error': 'Password validation failed',
                'details': list(e.messages)
            }, status=status.HTTP_400_BAD_REQUEST)
    else:
        return Response({
            'error': 'Invalid data',
            'details': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def check_username_view(request):
    """Check if username is available."""
    username = request.data.get('username')
    
    if not username:
        return Response({
            'error': 'Username is required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    is_available = not TenantUser.objects.filter(username=username).exists()
    
    return Response({
        'username': username,
        'available': is_available
    })

@api_view(['POST'])
@permission_classes([AllowAny])
def check_email_view(request):
    """Check if email is available."""
    email = request.data.get('email')
    
    if not email:
        return Response({
            'error': 'Email is required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    is_available = not TenantUser.objects.filter(email=email).exists()
    
    return Response({
        'email': email,
        'available': is_available
    })
```

### **3. Serializers**

#### **Authentication Serializers**
```python
# backend/tenants/serializers.py
from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import TenantUser, TenantRole

class LoginSerializer(serializers.Serializer):
    """Serializer for login requests."""
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, write_only=True)
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError('Invalid credentials')
            if not user.is_active:
                raise serializers.ValidationError('Account is disabled')
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Must include username and password')
        
        return attrs

class UserSerializer(serializers.ModelSerializer):
    """Serializer for user data."""
    password = serializers.CharField(write_only=True, required=False)
    password_confirm = serializers.CharField(write_only=True, required=False)
    
    class Meta:
        model = TenantUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'phone_number', 'department', 'employee_id', 'job_title',
            'is_tenant_admin', 'is_active', 'date_joined', 'last_login',
            'password', 'password_confirm'
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']
    
    def validate(self, attrs):
        """Validate password confirmation."""
        password = attrs.get('password')
        password_confirm = attrs.get('password_confirm')
        
        if password and password_confirm and password != password_confirm:
            raise serializers.ValidationError("Passwords don't match")
        
        return attrs
    
    def validate_password(self, value):
        """Validate password strength."""
        if value:
            validate_password(value)
        return value
    
    def create(self, validated_data):
        """Create user with hashed password."""
        validated_data.pop('password_confirm', None)
        password = validated_data.pop('password', None)
        
        user = TenantUser.objects.create(**validated_data)
        
        if password:
            user.set_password(password)
            user.save()
        
        return user
    
    def update(self, instance, validated_data):
        """Update user with password handling."""
        validated_data.pop('password_confirm', None)
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        return instance

class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile updates."""
    roles = serializers.SerializerMethodField()
    
    class Meta:
        model = TenantUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'phone_number', 'department', 'employee_id', 'job_title',
            'roles', 'is_tenant_admin', 'is_active', 'date_joined', 'last_login'
        ]
        read_only_fields = ['id', 'username', 'is_tenant_admin', 'date_joined', 'last_login']
    
    def get_roles(self, obj):
        """Get user roles."""
        return [role.name for role in obj.groups.all()]
```

### **4. URL Configuration**

#### **Authentication URLs**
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
    # Authentication endpoints
    path('auth/login/', views.login_view, name='login'),
    path('auth/logout/', views.logout_view, name='logout'),
    path('auth/register/', views.register_view, name='register'),
    path('auth/profile/', views.user_profile_view, name='profile'),
    path('auth/change-password/', views.change_password_view, name='change_password'),
    path('auth/check-username/', views.check_username_view, name='check_username'),
    path('auth/check-email/', views.check_email_view, name='check_email'),
    
    # API endpoints
    path('api/', include(router.urls)),
    
    # DRF authentication
    path('api/auth/', include('rest_framework.urls')),
]
```

### **5. Custom Authentication Classes**

#### **Tenant-Aware Authentication**
```python
# backend/tenants/authentication.py
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.contrib.auth import get_user_model

User = get_user_model()

class TenantTokenAuthentication(TokenAuthentication):
    """
    Custom token authentication that validates tenant context.
    """
    
    def authenticate_credentials(self, key):
        """Authenticate token with tenant validation."""
        user, token = super().authenticate_credentials(key)
        
        # Check if user is active
        if not user.is_active:
            raise AuthenticationFailed('User account is disabled.')
        
        # Check tenant context
        if hasattr(self.request, 'tenant') and self.request.tenant:
            if not hasattr(user, 'tenant') or user.tenant != self.request.tenant:
                raise AuthenticationFailed('User does not belong to this tenant.')
        
        return (user, token)

class SessionAuthentication(TokenAuthentication):
    """
    Custom session authentication for tenant context.
    """
    
    def authenticate(self, request):
        """Authenticate session with tenant validation."""
        user = getattr(request, 'user', None)
        
        if not user or not user.is_authenticated:
            return None
        
        # Check tenant context
        if hasattr(request, 'tenant') and request.tenant:
            if not hasattr(user, 'tenant') or user.tenant != request.tenant:
                return None
        
        return (user, None)
```

### **6. Permission Classes**

#### **Tenant-Aware Permissions**
```python
# backend/tenants/permissions.py
from rest_framework import permissions
from django.contrib.auth.models import AnonymousUser

class IsTenantUser(permissions.BasePermission):
    """
    Permission class to check if user belongs to current tenant.
    """
    
    def has_permission(self, request, view):
        """Check if user has permission for this tenant."""
        if isinstance(request.user, AnonymousUser):
            return False
        
        # Superusers can access everything
        if request.user.is_superuser:
            return True
        
        # Check tenant context
        if hasattr(request, 'tenant') and request.tenant:
            return hasattr(request.user, 'tenant') and request.user.tenant == request.tenant
        
        return True

class IsTenantAdmin(permissions.BasePermission):
    """
    Permission class to check if user is tenant admin.
    """
    
    def has_permission(self, request, view):
        """Check if user is tenant admin."""
        if isinstance(request.user, AnonymousUser):
            return False
        
        # Superusers can access everything
        if request.user.is_superuser:
            return True
        
        # Check if user is tenant admin
        return getattr(request.user, 'is_tenant_admin', False)

class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Permission class to check if user owns the object.
    """
    
    def has_object_permission(self, request, view, obj):
        """Check if user owns the object."""
        # Read permissions for any request
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions only for owner
        return obj.user == request.user

class HasTenantPermission(permissions.BasePermission):
    """
    Permission class to check specific tenant permissions.
    """
    
    def __init__(self, permission_name):
        self.permission_name = permission_name
    
    def has_permission(self, request, view):
        """Check if user has specific permission."""
        if isinstance(request.user, AnonymousUser):
            return False
        
        # Superusers can access everything
        if request.user.is_superuser:
            return True
        
        # Check specific permission
        return request.user.has_perm(self.permission_name)
```

### **7. Throttling Configuration**

#### **Authentication Throttling**
```python
# backend/tenants/throttling.py
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

class LoginThrottle(AnonRateThrottle):
    """Throttle for login attempts."""
    rate = '5/minute'
    scope = 'login'

class RegisterThrottle(AnonRateThrottle):
    """Throttle for registration attempts."""
    rate = '3/hour'
    scope = 'register'

class PasswordResetThrottle(AnonRateThrottle):
    """Throttle for password reset attempts."""
    rate = '3/hour'
    scope = 'password_reset'

class TenantUserThrottle(UserRateThrottle):
    """Throttle for tenant user actions."""
    rate = '1000/hour'
    scope = 'tenant_user'
```

### **8. Testing Authentication**

#### **Authentication Tests**
```python
# backend/testing/tests/test_authentication.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.authtoken.models import Token
from tenants.models import Client, Domain

User = get_user_model()

class AuthenticationTests(TestCase):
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
    
    def test_login_success(self):
        """Test successful login."""
        response = self.client.post('/api/auth/login/', {
            'username': 'testuser@1',
            'password': 'testpass123'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertIn('user', response.data)
    
    def test_login_failure(self):
        """Test failed login."""
        response = self.client.post('/api/auth/login/', {
            'username': 'testuser@1',
            'password': 'wrongpassword'
        })
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_logout(self):
        """Test logout."""
        # Login first
        self.client.force_authenticate(user=self.user)
        
        response = self.client.post('/api/auth/logout/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_user_profile(self):
        """Test user profile endpoint."""
        self.client.force_authenticate(user=self.user)
        
        response = self.client.get('/api/auth/profile/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['username'], 'testuser@1')
    
    def test_change_password(self):
        """Test password change."""
        self.client.force_authenticate(user=self.user)
        
        response = self.client.post('/api/auth/change-password/', {
            'old_password': 'testpass123',
            'new_password': 'newpass123'
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify password changed
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('newpass123'))
```

This focused file provides all essential DRF authentication for Phase 3 while maintaining compliance with our coding standards and documentation guidelines. 