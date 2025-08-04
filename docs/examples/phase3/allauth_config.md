# Phase 3: Django Allauth Configuration
## Essential Django Allauth Setup for Multi-Tenancy

### Overview

This document provides essential Django Allauth configuration examples for Phase 3, optimized for AI context limits.

**📚 Related Documentation:**
- `drf_authentication.md` - DRF authentication setup
- `jwt_authentication.md` - JWT authentication setup
- `social_auth.md` - Social authentication
- `validation.md` - Validation scripts

### **1. Allauth Settings Configuration**

#### **Base Allauth Settings**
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

# Allauth Configuration
ACCOUNT_AUTHENTICATION_METHOD = 'username_email'
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'
ACCOUNT_USERNAME_REQUIRED = True
ACCOUNT_USERNAME_MIN_LENGTH = 3
ACCOUNT_PASSWORD_MIN_LENGTH = 8
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_CONFIRMATION_EXPIRE_DAYS = 3
ACCOUNT_EMAIL_SUBJECT_PREFIX = '[Multi-Tenant SaaS] '
ACCOUNT_DEFAULT_HTTP_PROTOCOL = 'https'

# Allauth Forms
ACCOUNT_FORMS = {
    'signup': 'tenants.forms.CustomSignupForm',
    'login': 'tenants.forms.CustomLoginForm',
    'change_password': 'tenants.forms.CustomChangePasswordForm',
    'reset_password': 'tenants.forms.CustomResetPasswordForm',
}

# Allauth Adapters
ACCOUNT_ADAPTER = 'tenants.adapters.CustomAccountAdapter'
SOCIALACCOUNT_ADAPTER = 'tenants.adapters.CustomSocialAccountAdapter'

# Email Configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@example.com')

# Social Account Providers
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
    },
    'github': {
        'SCOPE': [
            'user',
            'repo',
        ],
    },
}
```

#### **Development Settings**
```python
# backend/core/settings/development.py
from .base import *

DEBUG = True

# Email backend for development
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Allauth development settings
ACCOUNT_EMAIL_VERIFICATION = 'none'  # Disable email verification in development
ACCOUNT_DEFAULT_HTTP_PROTOCOL = 'http'

# CORS settings for development
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = True  # Only for development
```

### **2. Custom Forms**

#### **Custom Signup Form**
```python
# backend/tenants/forms.py
from allauth.account.forms import SignupForm
from allauth.account.forms import LoginForm
from allauth.account.forms import ChangePasswordForm
from allauth.account.forms import ResetPasswordForm
from django import forms
from django.contrib.auth import get_user_model
from .models import Client

User = get_user_model()

class CustomSignupForm(SignupForm):
    """
    Custom signup form with tenant-specific fields.
    """
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    phone_number = forms.CharField(max_length=20, required=False)
    department = forms.CharField(max_length=100, required=False)
    employee_id = forms.CharField(max_length=50, required=False)
    job_title = forms.CharField(max_length=100, required=False)
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make email required
        self.fields['email'].required = True
        # Add placeholders
        self.fields['username'].widget.attrs['placeholder'] = 'Enter username'
        self.fields['email'].widget.attrs['placeholder'] = 'Enter email'
        self.fields['password1'].widget.attrs['placeholder'] = 'Enter password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Confirm password'
        self.fields['first_name'].widget.attrs['placeholder'] = 'Enter first name'
        self.fields['last_name'].widget.attrs['placeholder'] = 'Enter last name'
    
    def save(self, request):
        """Save user with tenant context."""
        user = super().save(request)
        
        # Set additional fields
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.phone_number = self.cleaned_data.get('phone_number', '')
        user.department = self.cleaned_data.get('department', '')
        user.employee_id = self.cleaned_data.get('employee_id', '')
        user.job_title = self.cleaned_data.get('job_title', '')
        
        # Set tenant if available
        if hasattr(request, 'tenant') and request.tenant:
            user.tenant = request.tenant
        
        user.save()
        return user

class CustomLoginForm(LoginForm):
    """
    Custom login form with tenant validation.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add placeholders
        self.fields['login'].widget.attrs['placeholder'] = 'Enter username or email'
        self.fields['password'].widget.attrs['placeholder'] = 'Enter password'
    
    def clean(self):
        """Validate login with tenant context."""
        cleaned_data = super().clean()
        
        # Additional tenant validation can be added here
        return cleaned_data

class CustomChangePasswordForm(ChangePasswordForm):
    """
    Custom change password form.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add placeholders
        self.fields['oldpassword'].widget.attrs['placeholder'] = 'Enter current password'
        self.fields['password1'].widget.attrs['placeholder'] = 'Enter new password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Confirm new password'

class CustomResetPasswordForm(ResetPasswordForm):
    """
    Custom reset password form.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add placeholders
        self.fields['email'].widget.attrs['placeholder'] = 'Enter your email'
```

### **3. Custom Adapters**

#### **Custom Account Adapter**
```python
# backend/tenants/adapters.py
from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings
from django.contrib.auth import get_user_model

User = get_user_model()

class CustomAccountAdapter(DefaultAccountAdapter):
    """
    Custom account adapter for tenant-specific functionality.
    """
    
    def save_user(self, request, user, form, commit=True):
        """Save user with tenant context."""
        user = super().save_user(request, user, form, commit=False)
        
        # Set tenant if available
        if hasattr(request, 'tenant') and request.tenant:
            user.tenant = request.tenant
        
        # Set additional fields from form
        if hasattr(form, 'cleaned_data'):
            user.first_name = form.cleaned_data.get('first_name', '')
            user.last_name = form.cleaned_data.get('last_name', '')
            user.phone_number = form.cleaned_data.get('phone_number', '')
            user.department = form.cleaned_data.get('department', '')
            user.employee_id = form.cleaned_data.get('employee_id', '')
            user.job_title = form.cleaned_data.get('job_title', '')
        
        if commit:
            user.save()
        
        return user
    
    def is_open_for_signup(self, request):
        """Check if signup is open for this tenant."""
        if hasattr(request, 'tenant') and request.tenant:
            # Check tenant settings for signup restrictions
            return getattr(request.tenant.settings, 'allow_signup', True)
        return True
    
    def get_login_redirect_url(self, request):
        """Get redirect URL after login."""
        if hasattr(request, 'tenant') and request.tenant:
            return f'/dashboard/'
        return '/'
    
    def get_logout_redirect_url(self, request):
        """Get redirect URL after logout."""
        return '/login/'
    
    def send_confirmation_mail(self, request, emailconfirmation, signup):
        """Send confirmation email with tenant context."""
        current_site = getattr(request, 'site', None)
        if hasattr(request, 'tenant') and request.tenant:
            # Customize email for tenant
            subject = f'[{request.tenant.name}] Confirm your email address'
        else:
            subject = 'Confirm your email address'
        
        # Send email with custom subject
        emailconfirmation.send_confirmation(request, signup, subject=subject)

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
        
        return user
    
    def save_user(self, request, sociallogin, form=None):
        """Save user with tenant context."""
        user = super().save_user(request, sociallogin, form)
        
        # Set tenant if available
        if hasattr(request, 'tenant') and request.tenant:
            user.tenant = request.tenant
            user.save()
        
        return user
```

### **4. URL Configuration**

#### **Allauth URLs**
```python
# backend/core/urls.py
from django.contrib import admin
from django.urls import path, include
from django_tenants import urls as tenant_urls
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Superadmin URLs (public schema)
    path('admin/', admin.site.urls),
    path('api/superadmin/', include('superadmin.urls')),
    path('api/health/', include('health.urls')),
    
    # Allauth URLs
    path('accounts/', include('allauth.urls')),
    path('api/auth/', include('dj_rest_auth.urls')),
    path('api/auth/registration/', include('dj_rest_auth.registration.urls')),
    
    # Static files
    *static(settings.STATIC_URL, document_root=settings.STATIC_ROOT),
    *static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT),
]

# Tenant-specific URLs
urlpatterns += tenant_urls.patterns
```

#### **Tenant Allauth URLs**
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
    # Allauth tenant-specific URLs
    path('accounts/', include('allauth.urls')),
    path('api/auth/', include('dj_rest_auth.urls')),
    path('api/auth/registration/', include('dj_rest_auth.registration.urls')),
    
    # API endpoints
    path('api/', include(router.urls)),
    
    # Custom authentication endpoints
    path('auth/custom-login/', views.custom_login_view, name='custom_login'),
    path('auth/custom-logout/', views.custom_logout_view, name='custom_logout'),
    path('auth/profile/', views.user_profile_view, name='profile'),
]
```

### **5. Custom Views**

#### **Custom Authentication Views**
```python
# backend/tenants/views.py
from allauth.account.views import LoginView, LogoutView, SignupView
from allauth.account.forms import LoginForm, SignupForm
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.generic import TemplateView
from django.shortcuts import redirect
from django.urls import reverse

class CustomLoginView(LoginView):
    """
    Custom login view with tenant context.
    """
    template_name = 'account/login.html'
    form_class = CustomLoginForm
    
    def get_success_url(self):
        """Get success URL after login."""
        if hasattr(self.request, 'tenant') and self.request.tenant:
            return f'/dashboard/'
        return '/'
    
    def form_valid(self, form):
        """Handle form validation with tenant context."""
        response = super().form_valid(form)
        
        # Set tenant context in session
        if hasattr(self.request, 'tenant') and self.request.tenant:
            self.request.session['tenant_id'] = self.request.tenant.id
        
        return response

class CustomLogoutView(LogoutView):
    """
    Custom logout view with tenant cleanup.
    """
    
    def get_next_url(self):
        """Get next URL after logout."""
        return '/login/'
    
    def dispatch(self, request, *args, **kwargs):
        """Handle logout with tenant cleanup."""
        # Clear tenant context from session
        if 'tenant_id' in request.session:
            del request.session['tenant_id']
        
        return super().dispatch(request, *args, **kwargs)

class CustomSignupView(SignupView):
    """
    Custom signup view with tenant context.
    """
    template_name = 'account/signup.html'
    form_class = CustomSignupForm
    
    def get_success_url(self):
        """Get success URL after signup."""
        if hasattr(self.request, 'tenant') and self.request.tenant:
            return f'/dashboard/'
        return '/'
    
    def form_valid(self, form):
        """Handle form validation with tenant context."""
        response = super().form_valid(form)
        
        # Set tenant context in session
        if hasattr(self.request, 'tenant') and self.request.tenant:
            self.request.session['tenant_id'] = self.request.tenant.id
        
        return response

@method_decorator(login_required, name='dispatch')
class UserProfileView(TemplateView):
    """
    User profile view with tenant context.
    """
    template_name = 'account/profile.html'
    
    def get_context_data(self, **kwargs):
        """Get context data with user profile."""
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        
        # Add tenant context
        if hasattr(self.request, 'tenant') and self.request.tenant:
            context['tenant'] = self.request.tenant
        
        return context
```

### **6. Email Templates**

#### **Custom Email Templates**
```html
<!-- backend/templates/account/email/email_confirmation_message.txt -->
{% load account %}
{% user_display user as user_display %}
{% load i18n %}
{% autoescape off %}
{% blocktrans with site_name=current_site.name site_domain=current_site.domain %}
Hello from {{ site_name }}!

You're receiving this e-mail because user {{ user_display }} has given this address to register an account.

To confirm this is correct, go to {{ activate_url }}
{% endblocktrans %}
{% endautoescape %}
```

```html
<!-- backend/templates/account/email/email_confirmation_subject.txt -->
{% load account %}
{% user_display user as user_display %}
{% load i18n %}
{% autoescape off %}
{% blocktrans with site_name=current_site.name %}
{{ site_name }} - Please confirm your e-mail address
{% endblocktrans %}
{% endautoescape %}
```

```html
<!-- backend/templates/account/email/password_reset_key_message.txt -->
{% load i18n %}{% autoescape off %}
{% blocktrans with site_name=current_site.name site_domain=current_site.domain %}
Hello from {{ site_name }}!

You're receiving this e-mail because you or someone else has requested a password for your user account at {{ site_domain }}.
It can be safely ignored if you did not request a password reset. Click the link below to reset your password.

{{ password_reset_url }}

If you did not request this, you can safely ignore this email.

{% endblocktrans %}
{% endautoescape %}
```

### **7. Social Authentication**

#### **Social Account Configuration**
```python
# backend/tenants/social.py
from allauth.socialaccount.models import SocialAccount
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.github.views import GitHubOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView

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
```

### **8. Testing Allauth**

#### **Allauth Tests**
```python
# backend/testing/tests/test_allauth.py
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from allauth.account.models import EmailAddress
from tenants.models import Client, Domain

User = get_user_model()

class AllauthTests(TestCase):
    def setUp(self):
        """Set up test data."""
        # Create site
        self.site = Site.objects.create(
            domain='test.localhost',
            name='Test Site'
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
        self.user = User.objects.create_user(
            username='testuser@1',
            email='test@example.com',
            password='testpass123',
            tenant=self.tenant
        )
        
        # Create email address
        self.email_address = EmailAddress.objects.create(
            user=self.user,
            email='test@example.com',
            primary=True,
            verified=True
        )
        
        # Create client
        self.client = Client()
    
    def test_signup(self):
        """Test user signup."""
        response = self.client.post('/accounts/signup/', {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'testpass123',
            'password2': 'testpass123',
            'first_name': 'New',
            'last_name': 'User',
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect after signup
    
    def test_login(self):
        """Test user login."""
        response = self.client.post('/accounts/login/', {
            'login': 'testuser@1',
            'password': 'testpass123',
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect after login
    
    def test_logout(self):
        """Test user logout."""
        # Login first
        self.client.force_login(self.user)
        
        response = self.client.get('/accounts/logout/')
        
        self.assertEqual(response.status_code, 302)  # Redirect after logout
    
    def test_password_reset(self):
        """Test password reset."""
        response = self.client.post('/accounts/password/reset/', {
            'email': 'test@example.com',
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect after request
```

This focused file provides all essential Django Allauth configuration for Phase 3 while maintaining compliance with our coding standards and documentation guidelines. 