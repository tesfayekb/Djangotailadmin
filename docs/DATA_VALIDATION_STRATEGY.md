# Data Validation Strategy
## Complete Data Validation Framework for Multi-Tenant SaaS Implementation

### Overview

This document provides a comprehensive data validation strategy for implementing the multi-tenant SaaS application from Phase 1 to Phase 10. It defines validation patterns, sanitization, and error handling.

**📚 Related Documentation:**
- `CODING_STANDARDS_PATTERNS.md` - Coding standards and patterns
- `ERROR_HANDLING_STRATEGY.md` - Error handling strategy
- `TESTING_STRATEGY_IMPLEMENTATION.md` - Testing strategy implementation

### **🎯 Validation Philosophy**

#### **Why Data Validation Matters**
1. **Security**: Prevent injection attacks and malicious input
2. **Data Integrity**: Ensure data quality and consistency
3. **User Experience**: Provide clear feedback on invalid input
4. **System Reliability**: Prevent crashes from invalid data
5. **Compliance**: Meet regulatory requirements for data handling

#### **Validation Types**
- **Input Validation**: Validate user input before processing
- **Business Logic Validation**: Validate domain-specific rules
- **Data Sanitization**: Clean and normalize input data
- **Output Validation**: Validate data before sending to client
- **Cross-Reference Validation**: Validate relationships between data

---

## **📋 PHASE-BY-PHASE VALIDATION STRATEGY**

### **Phase 1: Foundation Validation**

#### **1.1 Input Validation Framework**
**Key Validation Areas:**
- Required field validation
- String length validation
- Email format validation
- Username format validation
- Password strength validation
- Data type validation

**Essential Validation Pattern:**
```python
# core/validators.py
class BaseValidator:
    @staticmethod
    def validate_required(value: Any, field_name: str) -> None:
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValidationError(f"{field_name} is required")
    
    @staticmethod
    def validate_length(value: str, field_name: str, min_length: int = 0, max_length: int = None) -> None:
        if not isinstance(value, str):
            raise ValidationError(f"{field_name} must be a string")
        
        if len(value) < min_length:
            raise ValidationError(f"{field_name} must be at least {min_length} characters")
        
        if max_length and len(value) > max_length:
            raise ValidationError(f"{field_name} must be no more than {max_length} characters")
    
    @staticmethod
    def validate_email(email: str) -> None:
        email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        if not email_pattern.match(email):
            raise ValidationError("Invalid email format")
    
    @staticmethod
    def validate_username(username: str) -> None:
        username_pattern = re.compile(r'^[a-zA-Z0-9_]{3,30}$')
        if not username_pattern.match(username):
            raise ValidationError("Username must be 3-30 characters and contain only letters, numbers, and underscores")
    
    @staticmethod
    def validate_password(password: str) -> None:
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters long")
        
        if not re.search(r'[A-Z]', password):
            raise ValidationError("Password must contain at least one uppercase letter")
        
        if not re.search(r'[a-z]', password):
            raise ValidationError("Password must contain at least one lowercase letter")
        
        if not re.search(r'\d', password):
            raise ValidationError("Password must contain at least one number")
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError("Password must contain at least one special character")
    
    @staticmethod
    def sanitize_string(value: str) -> str:
        if not isinstance(value, str):
            return str(value)
        
        value = value.strip()
        value = value.replace('\x00', '')
        value = value.encode('utf-8').decode('utf-8')
        return value
```

#### **1.2 Model Validation**
**Key Validation Areas:**
- Model field validation
- Custom model validation
- Save-time validation
- Data integrity checks

**Essential Model Pattern:**
```python
# core/models.py
class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        abstract = True
    
    def clean(self):
        super().clean()
        self.validate_model_data()
    
    def validate_model_data(self):
        pass
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
```

### **Phase 2: Multi-Tenant Validation**

#### **2.1 Tenant Validation**
**Key Validation Areas:**
- Tenant name validation
- Domain format validation
- Tenant data validation
- Cross-tenant validation

**Essential Tenant Pattern:**
```python
# tenants/validators.py
class TenantValidator(BaseValidator):
    @staticmethod
    def validate_tenant_name(name: str) -> None:
        BaseValidator.validate_required(name, "Tenant name")
        BaseValidator.validate_length(name, "Tenant name", min_length=2, max_length=100)
        
        name_pattern = re.compile(r'^[a-zA-Z0-9\s\-_]+$')
        if not name_pattern.match(name):
            raise ValidationError("Tenant name can only contain letters, numbers, spaces, hyphens, and underscores")
    
    @staticmethod
    def validate_domain(domain: str) -> None:
        BaseValidator.validate_required(domain, "Domain")
        
        domain_pattern = re.compile(r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$')
        if not domain_pattern.match(domain):
            raise ValidationError("Invalid domain format")
        
        reserved_domains = ['localhost', '127.0.0.1', 'admin', 'api', 'www']
        if domain.lower() in reserved_domains:
            raise ValidationError("Domain name is reserved")
    
    @staticmethod
    def validate_tenant_data(data: dict) -> dict:
        required_fields = ['name', 'domain']
        for field in required_fields:
            if field not in data:
                raise ValidationError(f"Missing required field: {field}")
        
        TenantValidator.validate_tenant_name(data['name'])
        TenantValidator.validate_domain(data['domain'])
        
        sanitized_data = {
            'name': BaseValidator.sanitize_string(data['name']),
            'domain': BaseValidator.sanitize_string(data['domain']),
            'paid_until': data.get('paid_until', '2025-12-31'),
            'on_trial': data.get('on_trial', True),
        }
        
        return sanitized_data
```

#### **2.2 Tenant Model Validation**
**Key Validation Areas:**
- Model field constraints
- Unique constraint validation
- Business rule validation
- Data consistency checks

**Essential Model Pattern:**
```python
# tenants/models.py
class Client(BaseModel):
    name = models.CharField(
        max_length=100,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9\s\-_]+$',
                message='Tenant name can only contain letters, numbers, spaces, hyphens, and underscores'
            )
        ]
    )
    paid_until = models.DateField()
    on_trial = models.BooleanField(default=True)
    
    def clean(self):
        super().clean()
        TenantValidator.validate_tenant_name(self.name)
    
    def validate_model_data(self):
        if self.paid_until and self.paid_until < timezone.now().date():
            raise ValidationError("Paid until date cannot be in the past")

class Domain(BaseModel):
    domain = models.CharField(
        max_length=253,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$',
                message='Invalid domain format'
            )
        ]
    )
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='domains')
    is_primary = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ['name', 'tenant']
    
    def clean(self):
        super().clean()
        TenantValidator.validate_domain(self.domain)
```

### **Phase 3: Authentication Validation**

#### **3.1 User Input Validation**
**Key Validation Areas:**
- Login form validation
- Registration form validation
- Password reset validation
- Password change validation

**Essential Auth Pattern:**
```python
# auth/validators.py
class AuthValidator(BaseValidator):
    @staticmethod
    def validate_login_data(data: dict) -> dict:
        required_fields = ['username', 'password']
        for field in required_fields:
            if field not in data:
                raise ValidationError(f"Missing required field: {field}")
        
        sanitized_data = {
            'username': BaseValidator.sanitize_string(data['username']),
            'password': data['password'],
        }
        
        if not sanitized_data['username']:
            raise ValidationError("Username cannot be empty")
        
        if not sanitized_data['password']:
            raise ValidationError("Password cannot be empty")
        
        return sanitized_data
    
    @staticmethod
    def validate_registration_data(data: dict) -> dict:
        required_fields = ['username', 'email', 'password', 'confirm_password']
        for field in required_fields:
            if field not in data:
                raise ValidationError(f"Missing required field: {field}")
        
        sanitized_data = {
            'username': BaseValidator.sanitize_string(data['username']),
            'email': BaseValidator.sanitize_string(data['email']),
            'password': data['password'],
            'confirm_password': data['confirm_password'],
        }
        
        BaseValidator.validate_username(sanitized_data['username'])
        BaseValidator.validate_email(sanitized_data['email'])
        BaseValidator.validate_password(sanitized_data['password'])
        
        if sanitized_data['password'] != sanitized_data['confirm_password']:
            raise ValidationError("Passwords do not match")
        
        return sanitized_data
```

#### **3.2 User Model Validation**
**Key Validation Areas:**
- Username uniqueness validation
- Email format validation
- Password strength validation
- Tenant relationship validation

**Essential User Pattern:**
```python
# tenants/models.py
class TenantUser(AbstractUser, BaseModel):
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='users')
    is_tenant_admin = models.BooleanField(default=False)
    
    username = models.CharField(
        max_length=150,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9_]{3,30}$',
                message='Username must be 3-30 characters and contain only letters, numbers, and underscores'
            )
        ]
    )
    
    email = models.EmailField(
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
                message='Invalid email format'
            )
        ]
    )
    
    class Meta:
        unique_together = ('username', 'tenant')
    
    def clean(self):
        super().clean()
        AuthValidator.validate_username(self.username)
        AuthValidator.validate_email(self.email)
```

### **Phase 4: RBAC Validation**

#### **4.1 Role and Permission Validation**
**Key Validation Areas:**
- Role name validation
- Permission codename validation
- Role assignment validation
- Cross-tenant validation

**Essential RBAC Pattern:**
```python
# tenants/validators.py
class RBACValidator(BaseValidator):
    @staticmethod
    def validate_role_name(name: str) -> None:
        BaseValidator.validate_required(name, "Role name")
        BaseValidator.validate_length(name, "Role name", min_length=2, max_length=50)
        
        name_pattern = re.compile(r'^[a-zA-Z0-9_]+$')
        if not name_pattern.match(name):
            raise ValidationError("Role name can only contain letters, numbers, and underscores")
        
        reserved_roles = ['owner', 'admin', 'user', 'guest', 'system']
        if name.lower() in reserved_roles:
            raise ValidationError(f"Role name '{name}' is reserved")
    
    @staticmethod
    def validate_permission_codename(codename: str) -> None:
        BaseValidator.validate_required(codename, "Permission codename")
        BaseValidator.validate_length(codename, "Permission codename", min_length=3, max_length=100)
        
        codename_pattern = re.compile(r'^[a-zA-Z0-9_]+$')
        if not codename_pattern.match(codename):
            raise ValidationError("Permission codename can only contain letters, numbers, and underscores")
    
    @staticmethod
    def validate_role_data(data: dict) -> dict:
        required_fields = ['name', 'description']
        for field in required_fields:
            if field not in data:
                raise ValidationError(f"Missing required field: {field}")
        
        RBACValidator.validate_role_name(data['name'])
        BaseValidator.validate_length(data['description'], "Description", max_length=500)
        
        sanitized_data = {
            'name': BaseValidator.sanitize_string(data['name']),
            'description': BaseValidator.sanitize_string(data['description']),
            'permissions': data.get('permissions', []),
        }
        
        return sanitized_data
```

#### **4.2 RBAC Model Validation**
**Key Validation Areas:**
- Role uniqueness validation
- Permission assignment validation
- Tenant isolation validation
- Business rule validation

**Essential Model Pattern:**
```python
# tenants/models.py
class TenantRole(BaseModel):
    name = models.CharField(
        max_length=50,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9_]+$',
                message='Role name can only contain letters, numbers, and underscores'
            )
        ]
    )
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='roles')
    permissions = models.ManyToManyField('auth.Permission', blank=True)
    is_system_role = models.BooleanField(default=False)
    description = models.TextField(blank=True, max_length=500)
    
    class Meta:
        unique_together = ['name', 'tenant']
    
    def clean(self):
        super().clean()
        RBACValidator.validate_role_name(self.name)
        BaseValidator.validate_length(self.description, "Description", max_length=500)
    
    def validate_model_data(self):
        if TenantRole.objects.filter(name=self.name, tenant=self.tenant).exclude(pk=self.pk).exists():
            raise ValidationError("Role name must be unique within tenant")
```

### **Phase 5: UI Validation**

#### **5.1 Frontend Validation**
**Key Validation Areas:**
- Form input validation
- Real-time validation
- Error message display
- Validation state management

**Essential Validation Pattern:**
```typescript
// src/utils/validation.ts
export interface ValidationRule {
  required?: boolean;
  minLength?: number;
  maxLength?: number;
  pattern?: RegExp;
  custom?: (value: any) => string | null;
}

export class Validator {
  static validate(value: any, rules: ValidationRule[]): ValidationResult {
    const errors: string[] = [];
    
    for (const rule of rules) {
      if (rule.required && (!value || (typeof value === 'string' && !value.trim()))) {
        errors.push('This field is required');
        continue;
      }
      
      if (!value) continue;
      
      if (typeof value === 'string') {
        if (rule.minLength && value.length < rule.minLength) {
          errors.push(`Must be at least ${rule.minLength} characters`);
        }
        
        if (rule.maxLength && value.length > rule.maxLength) {
          errors.push(`Must be no more than ${rule.maxLength} characters`);
        }
        
        if (rule.pattern && !rule.pattern.test(value)) {
          errors.push('Invalid format');
        }
      }
      
      if (rule.custom) {
        const customError = rule.custom(value);
        if (customError) {
          errors.push(customError);
        }
      }
    }
    
    return {
      isValid: errors.length === 0,
      errors
    };
  }
  
  static validateEmail(email: string): ValidationResult {
    const emailPattern = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    
    return this.validate(email, [
      { required: true },
      { pattern: emailPattern, custom: (value) => 
        emailPattern.test(value) ? null : 'Invalid email format'
      }
    ]);
  }
  
  static validatePassword(password: string): ValidationResult {
    const errors: string[] = [];
    
    if (!password) {
      errors.push('Password is required');
    } else {
      if (password.length < 8) {
        errors.push('Password must be at least 8 characters');
      }
      
      if (!/[A-Z]/.test(password)) {
        errors.push('Password must contain at least one uppercase letter');
      }
      
      if (!/[a-z]/.test(password)) {
        errors.push('Password must contain at least one lowercase letter');
      }
      
      if (!/\d/.test(password)) {
        errors.push('Password must contain at least one number');
      }
      
      if (!/[!@#$%^&*(),.?":{}|<>]/.test(password)) {
        errors.push('Password must contain at least one special character');
      }
    }
    
    return {
      isValid: errors.length === 0,
      errors
    };
  }
  
  static sanitizeString(value: string): string {
    if (typeof value !== 'string') {
      return String(value);
    }
    
    value = value.trim();
    value = value.replace(/\x00/g, '');
    return value;
  }
}
```

#### **5.2 Form Validation Hook**
**Key Validation Areas:**
- Form-level validation
- Field-level validation
- Error state management
- Validation submission

**Essential Hook Pattern:**
```typescript
// src/hooks/useFormValidation.ts
export const useFormValidation = (options: UseFormValidationOptions) => {
  const [errors, setErrors] = useState<Record<string, string[]>>({});
  const [isValid, setIsValid] = useState(true);

  const validateField = useCallback((name: string, value: any) => {
    const rules = options.rules[name] || [];
    const result = Validator.validate(value, rules);
    
    setErrors(prev => ({
      ...prev,
      [name]: result.errors
    }));
    
    return result.isValid;
  }, [options.rules]);

  const validateForm = useCallback((data: Record<string, any>) => {
    const fieldErrors: Record<string, string[]> = {};
    let formIsValid = true;

    for (const [fieldName, rules] of Object.entries(options.rules)) {
      const value = data[fieldName];
      const result = Validator.validate(value, rules);
      
      if (!result.isValid) {
        fieldErrors[fieldName] = result.errors;
        formIsValid = false;
      }
    }

    setErrors(fieldErrors);
    setIsValid(formIsValid);
    
    return formIsValid;
  }, [options.rules]);

  const handleSubmit = useCallback((data: Record<string, any>) => {
    if (validateForm(data)) {
      options.onSubmit?.(data);
    }
  }, [validateForm, options.onSubmit]);

  return {
    errors,
    isValid,
    validateField,
    validateForm,
    handleSubmit
  };
};
```

### **Phase 6+: Advanced Validation**

#### **6.1 Cross-Reference Validation**
**Key Validation Areas:**
- Relationship validation
- Data consistency checks
- Dependency validation
- Business rule validation

**Essential Cross-Reference Pattern:**
```python
# core/validators.py
class CrossReferenceValidator(BaseValidator):
    @staticmethod
    def validate_tenant_user_relationship(user_id: int, tenant_id: int) -> bool:
        from tenants.models import TenantUser
        
        try:
            user = TenantUser.objects.get(id=user_id, tenant_id=tenant_id)
            return True
        except TenantUser.DoesNotExist:
            raise ValidationError("User does not belong to this tenant")
    
    @staticmethod
    def validate_role_permission_relationship(role_id: int, permission_id: int, tenant_id: int) -> bool:
        from tenants.models import TenantRole
        from django.contrib.auth.models import Permission
        
        try:
            role = TenantRole.objects.get(id=role_id, tenant_id=tenant_id)
            permission = Permission.objects.get(id=permission_id)
            return True
        except (TenantRole.DoesNotExist, Permission.DoesNotExist):
            raise ValidationError("Invalid role or permission")
    
    @staticmethod
    def validate_data_consistency(data: dict, rules: dict) -> dict:
        validated_data = {}
        
        for field_name, field_rules in rules.items():
            if field_name in data:
                value = data[field_name]
                
                if 'type' in field_rules:
                    if not isinstance(value, field_rules['type']):
                        raise ValidationError(f"{field_name} must be of type {field_rules['type'].__name__}")
                
                if 'depends_on' in field_rules:
                    dependent_field = field_rules['depends_on']
                    if dependent_field in data:
                        if not CrossReferenceValidator.validate_dependency(value, data[dependent_field]):
                            raise ValidationError(f"{field_name} is invalid based on {dependent_field}")
                
                validated_data[field_name] = value
        
        return validated_data
```

#### **6.2 Business Logic Validation**
**Key Validation Areas:**
- Tenant limits validation
- Subscription status validation
- Feature access validation
- Business rule enforcement

**Essential Business Logic Pattern:**
```python
# core/validators.py
class BusinessLogicValidator(BaseValidator):
    @staticmethod
    def validate_tenant_limits(tenant: 'Client', action: str) -> None:
        from tenants.models import TenantUser
        
        user_count = TenantUser.objects.filter(tenant=tenant).count()
        
        if action == 'create_user' and user_count >= tenant.user_limit:
            raise ValidationError("User limit reached for this tenant")
        
        if action == 'create_role' and tenant.roles.count() >= 10:
            raise ValidationError("Maximum number of roles reached")
    
    @staticmethod
    def validate_subscription_status(tenant: 'Client') -> None:
        from django.utils import timezone
        
        if tenant.paid_until < timezone.now().date():
            raise ValidationError("Tenant subscription has expired")
    
    @staticmethod
    def validate_feature_access(tenant: 'Client', feature: str) -> None:
        available_features = tenant.get_available_features()
        
        if feature not in available_features:
            raise ValidationError(f"Feature '{feature}' is not available for this tenant")
```

---

## **🔧 VALIDATION VALIDATION**

### **Pre-Validation Checks**
```bash
# Test validation
python manage.py test tests.test_validation

# Check validation coverage
coverage run --source='.' manage.py test tests.test_validation
coverage report
```

### **Post-Validation Validation**
```bash
# Test validation in API
curl -X POST http://localhost:8000/api/v1/users/ \
  -H "Content-Type: application/json" \
  -d '{"username": "test", "email": "invalid-email", "password": "weak"}'

# Test frontend validation
npm run test -- --testPathPattern=validation
```

### **Validation Best Practices**

#### **Input Sanitization**
- Always sanitize user input
- Remove dangerous characters
- Normalize data formats
- Validate data types

#### **Error Messages**
- Provide clear, user-friendly messages
- Avoid technical jargon
- Include actionable suggestions
- Maintain consistency

#### **Performance**
- Validate early in the process
- Cache validation results
- Use efficient validation algorithms
- Avoid redundant validations

This validation strategy ensures data integrity and prevents the major issues identified in the analysis. 