# Phase 3: Authentication System
## Complete Implementation Guide

### Overview

This document provides the complete implementation guide for Phase 3: Authentication System of the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview
- `PHASE_3_REVIEW_ENHANCEMENT.md` - Phase 3 comprehensive review
- `phases/PHASE_2_BACKEND.md` - Previous phase implementation
- `phases/PHASE_4_RBAC.md` - Next phase implementation
- `features/AUTHENTICATION_OVERVIEW.md` - Authentication overview

### **Phase 3: Authentication System (Week 3)**

#### **3.1 DRF Authentication Setup**

**Configure DRF Authentication:**
```python
# backend/core/settings/base.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# Add to INSTALLED_APPS
INSTALLED_APPS += [
    'rest_framework.authtoken',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
]
```

**Create Authentication Views:**
```python
# backend/tenants/views.py
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from django.views.decorators.csrf import csrf_exempt

@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
def login_view(request):
    """User login endpoint."""
    username = request.data.get('username')
    password = request.data.get('password')
    
    if username and password:
        user = authenticate(username=username, password=password)
        if user:
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'token': token.key,
                'user_id': user.pk,
                'username': user.username,
                'email': user.email,
            })
        else:
            return Response({
                'error': 'Invalid credentials'
            }, status=status.HTTP_401_UNAUTHORIZED)
    else:
        return Response({
            'error': 'Username and password required'
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def logout_view(request):
    """User logout endpoint."""
    request.user.auth_token.delete()
    return Response({'message': 'Logged out successfully'})
```

#### **3.2 Django Allauth Configuration**

**Allauth Settings:**
```python
# backend/core/settings/base.py
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

# Allauth Configuration
ACCOUNT_AUTHENTICATION_METHOD = 'username_email'
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'
ACCOUNT_USERNAME_REQUIRED = True
ACCOUNT_PASSWORD_MIN_LENGTH = 8
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_CONFIRMATION_EXPIRE_DAYS = 3

# Email Configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-email@gmail.com'
EMAIL_HOST_PASSWORD = 'your-app-password'
```

**Email Templates:**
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

#### **3.3 Password Reset Implementation**

**Password Reset Views:**
```python
# backend/tenants/views.py
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes

@api_view(['POST'])
@permission_classes([AllowAny])
def password_reset_request(request):
    """Password reset request endpoint."""
    email = request.data.get('email')
    if email:
        form = PasswordResetForm({'email': email})
        if form.is_valid():
            form.save(
                request=request,
                email_template_name='registration/password_reset_email.html',
                subject_template_name='registration/password_reset_subject.txt'
            )
            return Response({
                'message': 'Password reset email sent'
            })
        else:
            return Response({
                'error': 'Invalid email address'
            }, status=status.HTTP_400_BAD_REQUEST)
    else:
        return Response({
            'error': 'Email required'
        }, status=status.HTTP_400_BAD_REQUEST)
```

#### **3.4 Multi-Factor Authentication (MFA)**

**MFA Implementation:**
```python
# backend/tenants/mfa.py
import pyotp
from django.conf import settings

class MFAService:
    def __init__(self):
        self.secret_key = settings.MFA_SECRET_KEY
    
    def generate_totp_secret(self, user_id):
        """Generate TOTP secret for user."""
        return pyotp.random_base32()
    
    def verify_totp(self, secret, token):
        """Verify TOTP token."""
        totp = pyotp.TOTP(secret)
        return totp.verify(token)
    
    def generate_qr_code(self, secret, user_email):
        """Generate QR code for MFA setup."""
        totp = pyotp.TOTP(secret)
        provisioning_uri = totp.provisioning_uri(
            name=user_email,
            issuer_name="Your SaaS App"
        )
        return provisioning_uri
```

**MFA Views:**
```python
# backend/tenants/views.py
from .mfa import MFAService

@api_view(['POST'])
def setup_mfa(request):
    """Setup MFA for user."""
    mfa_service = MFAService()
    secret = mfa_service.generate_totp_secret(request.user.id)
    
    # Store secret temporarily
    request.session['mfa_secret'] = secret
    
    qr_code_url = mfa_service.generate_qr_code(secret, request.user.email)
    
    return Response({
        'secret': secret,
        'qr_code_url': qr_code_url
    })

@api_view(['POST'])
def verify_mfa(request):
    """Verify MFA token."""
    token = request.data.get('token')
    secret = request.session.get('mfa_secret')
    
    if not secret or not token:
        return Response({
            'error': 'Invalid MFA setup'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    mfa_service = MFAService()
    if mfa_service.verify_totp(secret, token):
        # Store MFA secret permanently
        request.user.mfa_secret = secret
        request.user.mfa_enabled = True
        request.user.save()
        
        del request.session['mfa_secret']
        
        return Response({
            'message': 'MFA setup successful'
        })
    else:
        return Response({
            'error': 'Invalid token'
        }, status=status.HTTP_400_BAD_REQUEST)
```

### **Deliverables**

#### **Technical Requirements**
- [ ] DRF authentication with tokens implemented
- [ ] Django allauth configured for user management
- [ ] Email verification system working
- [ ] Password reset functionality implemented
- [ ] Multi-factor authentication (MFA) configured
- [ ] Security headers and CSRF protection active

#### **Testing Requirements**
- [ ] Authentication unit tests
- [ ] API authentication tests
- [ ] Security vulnerability tests
- [ ] MFA functionality tests
- [ ] Email verification tests
- [ ] Password reset tests

#### **Quality Requirements**
- [ ] All authentication flows working
- [ ] Security requirements satisfied
- [ ] Email templates configured
- [ ] MFA setup functional
- [ ] Password policies enforced
- [ ] Session management secure

### **Testing Strategy**

#### **Unit Tests**
```python
# backend/testing/tests/test_authentication.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token

User = get_user_model()

class AuthenticationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_user_login(self):
        """Test user login functionality."""
        response = self.client.post('/api/login/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.data)
    
    def test_user_logout(self):
        """Test user logout functionality."""
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        
        response = self.client.post('/api/logout/')
        self.assertEqual(response.status_code, 200)
```

#### **Integration Tests**
```python
# backend/testing/tests/test_mfa.py
from django.test import TestCase
from tenants.mfa import MFAService

class MFATests(TestCase):
    def setUp(self):
        self.mfa_service = MFAService()
        self.secret = self.mfa_service.generate_totp_secret(1)
    
    def test_totp_generation(self):
        """Test TOTP secret generation."""
        secret = self.mfa_service.generate_totp_secret(1)
        self.assertIsNotNone(secret)
        self.assertEqual(len(secret), 32)
    
    def test_totp_verification(self):
        """Test TOTP token verification."""
        import pyotp
        totp = pyotp.TOTP(self.secret)
        token = totp.now()
        
        result = self.mfa_service.verify_totp(self.secret, token)
        self.assertTrue(result)
```

#### **E2E Tests**
```typescript
// frontend/tests/e2e/authentication.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Authentication E2E', () => {
  test('should login successfully', async ({ page }) => {
    await page.goto('http://localhost:3000/login');
    
    await page.fill('[name="username"]', 'testuser');
    await page.fill('[name="password"]', 'testpass123');
    await page.click('button[type="submit"]');
    
    await expect(page).toHaveURL(/dashboard/);
    await expect(page.locator('.user-menu')).toBeVisible();
  });
  
  test('should setup MFA', async ({ page }) => {
    await page.goto('http://localhost:3000/settings/security');
    
    await page.click('[data-testid="setup-mfa"]');
    await expect(page.locator('.qr-code')).toBeVisible();
    
    // Complete MFA setup flow
    await page.fill('[name="mfa-token"]', '123456');
    await page.click('button[type="submit"]');
    
    await expect(page.locator('.mfa-success')).toBeVisible();
  });
});
```

### **✅ PHASE 3 VALIDATION CHECKLIST**

#### **⚠️ CRITICAL: Complete ALL items before proceeding to Phase 4**

#### **DRF Authentication Validation**
- [ ] `djangorestframework` package installed and configured
- [ ] Token authentication configured in settings
- [ ] JWT authentication configured (if using JWT)
- [ ] Session authentication configured for web interface
- [ ] Authentication classes properly set in views
- [ ] Authentication middleware configured
- [ ] Token generation and validation working
- [ ] Token refresh functionality implemented

#### **Django Allauth Configuration Validation**
- [ ] `django-allauth` package installed and configured
- [ ] Allauth settings properly configured in settings.py
- [ ] Email backend configured for allauth
- [ ] Social authentication providers configured (if needed)
- [ ] Allauth URLs included in main URL configuration
- [ ] Allauth templates customized for multi-tenancy
- [ ] Tenant-aware allauth adapters implemented
- [ ] Allauth forms customized for tenant isolation

#### **Email Verification System Validation**
- [ ] Email verification templates created
- [ ] Email verification views implemented
- [ ] Email verification URLs configured
- [ ] Email verification tokens generated securely
- [ ] Email verification flow tested
- [ ] Email templates responsive and branded
- [ ] Email delivery working in all environments
- [ ] Email verification expiration configured

#### **Password Reset Functionality Validation**
- [ ] Password reset templates created
- [ ] Password reset views implemented
- [ ] Password reset URLs configured
- [ ] Password reset tokens generated securely
- [ ] Password reset flow tested
- [ ] Password reset email templates created
- [ ] Password reset expiration configured
- [ ] Password reset security measures implemented

#### **Multi-Factor Authentication Validation**
- [ ] MFA package installed (django-mfa or similar)
- [ ] TOTP secret generation working
- [ ] QR code generation for MFA setup
- [ ] MFA verification working
- [ ] MFA backup codes generated
- [ ] MFA recovery process implemented
- [ ] MFA device management interface
- [ ] MFA enforcement policies configured

#### **Security Configuration Validation**
- [ ] Security headers configured (HSTS, CSP, etc.)
- [ ] CSRF protection enabled and working
- [ ] XSS protection implemented
- [ ] SQL injection protection verified
- [ ] Password policies enforced
- [ ] Account lockout policies configured
- [ ] Session security configured
- [ ] Rate limiting implemented

#### **API Authentication Validation**
- [ ] API authentication endpoints working
- [ ] API token generation working
- [ ] API token validation working
- [ ] API permission checks working
- [ ] API rate limiting configured
- [ ] API security headers set
- [ ] API authentication tests passing
- [ ] API documentation updated

#### **Testing Infrastructure Validation**
- [ ] Authentication unit tests written and passing
- [ ] API authentication tests completed
- [ ] Security vulnerability tests implemented
- [ ] MFA functionality tests passing
- [ ] Email verification tests completed
- [ ] Password reset tests passing
- [ ] Integration tests for auth flows
- [ ] E2E tests for authentication

### **🚨 BLOCKING ISSUES (Must be resolved before proceeding)**

#### **Critical Errors**
- [ ] No authentication errors in logs
- [ ] No security vulnerability warnings
- [ ] No email delivery failures
- [ ] No MFA setup errors
- [ ] No password reset failures

#### **Configuration Issues**
- [ ] All authentication settings properly configured
- [ ] Email backend working in all environments
- [ ] MFA secrets properly generated and stored
- [ ] Security headers properly set
- [ ] CSRF tokens working correctly

### **📊 Validation Summary**

#### **Required for Phase 4**
- [ ] Authentication system fully functional
- [ ] User management working correctly
- [ ] Security measures implemented
- [ ] Email verification working
- [ ] MFA system operational
- [ ] Testing infrastructure ready

#### **Dependencies for Phase 4**
- [ ] User models properly configured for RBAC
- [ ] Permission system ready for integration
- [ ] Session management configured
- [ ] Security middleware in place
- [ ] Audit logging prepared

### **Next Steps**

After completing Phase 3, proceed to:
1. **Phase 4: RBAC System** - Role-based access control
2. **Phase 5: TailAdmin Integration** - UI component integration
3. **Phase 6: Navigation System** - Dynamic navigation and UX
4. **Phase 7: Testing Implementation** - Comprehensive testing suite

### **Cross-Reference Documentation**

This document references and is referenced by:
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview
- `PHASE_3_REVIEW_ENHANCEMENT.md` - Phase 3 comprehensive review
- `phases/PHASE_2_BACKEND.md` - Previous phase implementation
- `phases/PHASE_4_RBAC.md` - Next phase implementation
- `features/AUTHENTICATION_OVERVIEW.md` - Authentication overview
- `security/SECURITY_OVERVIEW.md` - Security overview 