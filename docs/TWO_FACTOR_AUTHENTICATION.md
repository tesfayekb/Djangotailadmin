# Two-Factor Authentication Implementation
## Complete MFA Implementation for Multi-Tenant SaaS

### Overview

This document provides the complete two-factor authentication implementation for the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `features/AUTHENTICATION_OVERVIEW.md` - Authentication overview
- `ENTERPRISE_SECURITY_SYSTEM.md` - Security system implementation
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order guide
- `phases/PHASE_3_AUTH.md` - Phase 3 authentication implementation
- `UI_STRUCTURE_PERMISSIONS_ROLES.md` - UI structure implementation

### **🔐 MFA Architecture**

#### **Core Components**
1. **TOTP Implementation** - Time-based one-time passwords
2. **QR Code Generation** - Setup QR codes for authenticator apps
3. **Backup Codes** - Emergency access codes
4. **SMS Authentication** - SMS-based verification
5. **Email Authentication** - Email-based verification
6. **Recovery Process** - Account recovery procedures

#### **Implementation Strategy**
```python
# backend/security/mfa/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinLengthValidator
import pyotp
import secrets

class MFAConfig(models.Model):
    AUTH_METHODS = [
        ('totp', 'Authenticator App'),
        ('sms', 'SMS'),
        ('email', 'Email'),
        ('backup', 'Backup Codes'),
    ]
    
    user = models.OneToOneField(get_user_model(), on_delete=models.CASCADE)
    secret_key = models.CharField(max_length=32, validators=[MinLengthValidator(32)])
    is_enabled = models.BooleanField(default=False)
    preferred_method = models.CharField(max_length=20, choices=AUTH_METHODS, default='totp')
    backup_codes = models.JSONField(default=list)
    phone_number = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'MFA Configuration'
        verbose_name_plural = 'MFA Configurations'
    
    def __str__(self):
        return f"MFA for {self.user.username}"
    
    def generate_secret(self):
        """Generate a new TOTP secret."""
        self.secret_key = pyotp.random_base32()
        return self.secret_key
    
    def generate_backup_codes(self, count=10):
        """Generate backup codes."""
        codes = []
        for _ in range(count):
            code = secrets.token_hex(4).upper()
            codes.append(code)
        self.backup_codes = codes
        return codes
    
    def verify_totp(self, token):
        """Verify TOTP token."""
        totp = pyotp.TOTP(self.secret_key)
        return totp.verify(token, valid_window=1)
    
    def use_backup_code(self, code):
        """Use a backup code."""
        if code in self.backup_codes:
            self.backup_codes.remove(code)
            self.save()
            return True
        return False

class MFAAttempt(models.Model):
    ATTEMPT_TYPES = [
        ('totp', 'TOTP'),
        ('sms', 'SMS'),
        ('email', 'Email'),
        ('backup', 'Backup Code'),
    ]
    
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    attempt_type = models.CharField(max_length=20, choices=ATTEMPT_TYPES)
    success = models.BooleanField()
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['success']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.attempt_type} - {'Success' if self.success else 'Failed'}"
```

### **🔧 MFA Service Implementation**

#### **MFA Service**
```python
# backend/security/mfa/services.py
import pyotp
import qrcode
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from .models import MFAConfig, MFAAttempt
import secrets

class MFAService:
    @staticmethod
    def setup_totp(user):
        """Set up TOTP for a user."""
        config, created = MFAConfig.objects.get_or_create(user=user)
        
        if not config.secret_key:
            config.generate_secret()
            config.save()
        
        # Generate QR code
        totp = pyotp.TOTP(config.secret_key)
        provisioning_uri = totp.provisioning_uri(
            name=user.email,
            issuer_name=settings.SITE_NAME
        )
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(provisioning_uri)
        qr.make(fit=True)
        
        return {
            'secret': config.secret_key,
            'qr_code': qr.make_image(fill_color="black", back_color="white"),
            'provisioning_uri': provisioning_uri
        }
    
    @staticmethod
    def verify_totp(user, token):
        """Verify TOTP token."""
        try:
            config = MFAConfig.objects.get(user=user)
            success = config.verify_totp(token)
            
            # Log attempt
            MFAAttempt.objects.create(
                user=user,
                attempt_type='totp',
                success=success,
                ip_address='',  # Will be set by middleware
                user_agent=''
            )
            
            return success
        except MFAConfig.DoesNotExist:
            return False
    
    @staticmethod
    def send_sms_code(user, phone_number):
        """Send SMS verification code."""
        config, created = MFAConfig.objects.get_or_create(user=user)
        config.phone_number = phone_number
        config.save()
        
        # Generate SMS code
        code = secrets.token_hex(3).upper()
        
        # Store code in cache with expiration
        cache_key = f'sms_code:{user.id}'
        cache.set(cache_key, code, timeout=300)  # 5 minutes
        
        # Send SMS (implement with your SMS provider)
        # send_sms(phone_number, f"Your verification code is: {code}")
        
        return True
    
    @staticmethod
    def verify_sms_code(user, code):
        """Verify SMS code."""
        cache_key = f'sms_code:{user.id}'
        stored_code = cache.get(cache_key)
        
        success = stored_code == code
        
        if success:
            cache.delete(cache_key)
        
        # Log attempt
        MFAAttempt.objects.create(
            user=user,
            attempt_type='sms',
            success=success,
            ip_address='',
            user_agent=''
        )
        
        return success
    
    @staticmethod
    def send_email_code(user):
        """Send email verification code."""
        config, created = MFAConfig.objects.get_or_create(user=user)
        
        # Generate email code
        code = secrets.token_hex(3).upper()
        
        # Store code in cache
        cache_key = f'email_code:{user.id}'
        cache.set(cache_key, code, timeout=300)  # 5 minutes
        
        # Send email
        send_mail(
            subject='Your verification code',
            message=f'Your verification code is: {code}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
        )
        
        return True
    
    @staticmethod
    def verify_email_code(user, code):
        """Verify email code."""
        cache_key = f'email_code:{user.id}'
        stored_code = cache.get(cache_key)
        
        success = stored_code == code
        
        if success:
            cache.delete(cache_key)
        
        # Log attempt
        MFAAttempt.objects.create(
            user=user,
            attempt_type='email',
            success=success,
            ip_address='',
            user_agent=''
        )
        
        return success
    
    @staticmethod
    def verify_backup_code(user, code):
        """Verify backup code."""
        try:
            config = MFAConfig.objects.get(user=user)
            success = config.use_backup_code(code)
            
            # Log attempt
            MFAAttempt.objects.create(
                user=user,
                attempt_type='backup',
                success=success,
                ip_address='',
                user_agent=''
            )
            
            return success
        except MFAConfig.DoesNotExist:
            return False
    
    @staticmethod
    def enable_mfa(user, method='totp'):
        """Enable MFA for a user."""
        config, created = MFAConfig.objects.get_or_create(user=user)
        config.is_enabled = True
        config.preferred_method = method
        
        # Generate backup codes if not already generated
        if not config.backup_codes:
            config.generate_backup_codes()
        
        config.save()
        return config
    
    @staticmethod
    def disable_mfa(user):
        """Disable MFA for a user."""
        try:
            config = MFAConfig.objects.get(user=user)
            config.is_enabled = False
            config.save()
            return True
        except MFAConfig.DoesNotExist:
            return False
```

### **🎨 Frontend MFA Implementation**

#### **MFA Setup Component**
```typescript
// frontend/tailadmin-custom/src/components/auth/MFASetup.tsx
import React, { useState, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { apiService } from '@/services/api';

interface MFASetupProps {
  onComplete: () => void;
}

export const MFASetup: React.FC<MFASetupProps> = ({ onComplete }) => {
  const [step, setStep] = useState<'setup' | 'verify' | 'complete'>('setup');
  const [qrCode, setQrCode] = useState<string>('');
  const [secret, setSecret] = useState<string>('');
  const [token, setToken] = useState<string>('');
  const [backupCodes, setBackupCodes] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>('');

  const { user } = useAuth();

  useEffect(() => {
    setupMFA();
  }, []);

  const setupMFA = async () => {
    try {
      setLoading(true);
      const response = await apiService.post('/auth/mfa/setup/');
      
      if (response.data) {
        setQrCode(response.data.qr_code);
        setSecret(response.data.secret);
        setStep('verify');
      }
    } catch (error) {
      setError('Failed to setup MFA');
    } finally {
      setLoading(false);
    }
  };

  const verifyToken = async () => {
    try {
      setLoading(true);
      const response = await apiService.post('/auth/mfa/verify/', {
        token
      });
      
      if (response.data.success) {
        setBackupCodes(response.data.backup_codes);
        setStep('complete');
      } else {
        setError('Invalid verification code');
      }
    } catch (error) {
      setError('Verification failed');
    } finally {
      setLoading(false);
    }
  };

  const handleComplete = () => {
    onComplete();
  };

  return (
    <div className="max-w-md mx-auto p-6 bg-white rounded-lg shadow-md">
      <h2 className="text-2xl font-bold mb-6">Set up Two-Factor Authentication</h2>
      
      {step === 'setup' && (
        <div className="text-center">
          <p>Setting up MFA...</p>
        </div>
      )}
      
      {step === 'verify' && (
        <div>
          <div className="mb-4">
            <h3 className="text-lg font-semibold mb-2">Scan QR Code</h3>
            <p className="text-sm text-gray-600 mb-4">
              Scan this QR code with your authenticator app
            </p>
            {qrCode && (
              <div className="flex justify-center mb-4">
                <img src={qrCode} alt="QR Code" className="border" />
              </div>
            )}
          </div>
          
          <div className="mb-4">
            <label className="block text-sm font-medium mb-2">
              Verification Code
            </label>
            <input
              type="text"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
              placeholder="Enter 6-digit code"
            />
          </div>
          
          {error && (
            <div className="mb-4 text-red-600 text-sm">{error}</div>
          )}
          
          <button
            onClick={verifyToken}
            disabled={loading || token.length !== 6}
            className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 disabled:opacity-50"
          >
            {loading ? 'Verifying...' : 'Verify'}
          </button>
        </div>
      )}
      
      {step === 'complete' && (
        <div>
          <div className="mb-4">
            <h3 className="text-lg font-semibold mb-2">Backup Codes</h3>
            <p className="text-sm text-gray-600 mb-4">
              Save these backup codes in a secure location. You can use them to access your account if you lose your authenticator device.
            </p>
            <div className="bg-gray-100 p-4 rounded-md">
              <div className="grid grid-cols-2 gap-2">
                {backupCodes.map((code, index) => (
                  <div key={index} className="font-mono text-sm">
                    {code}
                  </div>
                ))}
              </div>
            </div>
          </div>
          
          <button
            onClick={handleComplete}
            className="w-full bg-green-600 text-white py-2 px-4 rounded-md hover:bg-green-700"
          >
            Complete Setup
          </button>
        </div>
      )}
    </div>
  );
};
```

### **🔗 Cross-Reference Updates**

This document is referenced by:
- `features/AUTHENTICATION_OVERVIEW.md` - Authentication overview
- `ENTERPRISE_SECURITY_SYSTEM.md` - Security system
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order
- `phases/PHASE_3_AUTH.md` - Phase 3 authentication
- `UI_STRUCTURE_PERMISSIONS_ROLES.md` - UI structure

### **📋 Implementation Checklist**

#### **MFA Implementation**
- [ ] Implement TOTP authentication
- [ ] Set up QR code generation
- [ ] Create backup codes system
- [ ] Add SMS authentication
- [ ] Implement email authentication
- [ ] Create MFA setup UI
- [ ] Add verification components
- [ ] Set up recovery process
- [ ] Implement MFA middleware
- [ ] Add MFA testing

#### **Testing Requirements**
- [ ] TOTP verification tests
- [ ] QR code generation tests
- [ ] Backup code tests
- [ ] SMS authentication tests
- [ ] Email authentication tests
- [ ] MFA setup flow tests
- [ ] Recovery process tests
- [ ] Security vulnerability tests

### **🎯 Success Criteria**

#### **MFA Requirements**
- [ ] TOTP authentication working
- [ ] QR code generation functional
- [ ] Backup codes system operational
- [ ] SMS authentication implemented
- [ ] Email authentication working
- [ ] MFA setup UI complete
- [ ] Verification process secure
- [ ] Recovery process functional
- [ ] MFA middleware active
- [ ] Comprehensive testing passed

This two-factor authentication implementation provides comprehensive MFA capabilities for the multi-tenant SaaS application, ensuring enhanced security and user account protection. 