# Coding Standards and Patterns
## Consistent Code Patterns for Multi-Tenant SaaS Implementation

### Overview

This document provides comprehensive coding standards and patterns for implementing the multi-tenant SaaS application. It ensures consistent code style, patterns, and practices across all phases.

**📚 Related Documentation:**
- `IMPLEMENTATION_DEPENDENCIES_MAP.md` - Implementation dependencies
- `DATABASE_MIGRATION_SEQUENCES.md` - Database migration sequences
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview

### **🎯 Coding Philosophy**

#### **Why Standards Matter**
1. **Consistency**: Uniform code across the entire project
2. **Maintainability**: Easy to understand and modify
3. **Team Collaboration**: Clear patterns for team members
4. **AI Implementation**: Consistent patterns for AI assistance
5. **Quality Assurance**: Predictable code structure

#### **Core Principles**
- **Readability First**: Code should be self-documenting
- **Consistency Over Perfection**: Uniform patterns are better than perfect but inconsistent code
- **Simple Over Complex**: Prefer simple, clear solutions
- **Testable Code**: All code should be easily testable
- **Security by Design**: Security considerations in every pattern

---

## **🐍 PYTHON/DJANGO STANDARDS**

### **File Structure**
```
backend/
├── core/
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   └── wsgi.py
├── tenants/
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   ├── permissions.py
│   └── services.py
└── apps/
    ├── __init__.py
    ├── admin.py
    ├── apps.py
    └── migrations/
```

### **Import Standards**
```python
# Standard library imports
import os
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Optional

# Third-party imports
from django.db import models
from django.contrib.auth.models import AbstractUser
from rest_framework import serializers
from rest_framework.viewsets import ModelViewSet

# Local imports
from core.models import BaseModel
from tenants.permissions import TenantPermission
from tenants.services import TenantService
```

### **Model Patterns**

#### **Base Model Pattern**
```python
# core/models.py
class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        abstract = True
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.__class__.__name__} {self.pk}"
```

## **📋 STANDARDIZED MODEL DEFINITIONS**

### **⚠️ CRITICAL: These are the ONLY model definitions to use**

**Source of Truth**: This document contains the ONLY valid model definitions for the entire project. All other documents should reference these definitions.

### **Core Models**

#### **Base Model (Abstract)**
```python
# backend/core/models.py
from django.db import models

class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        abstract = True
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.__class__.__name__} {self.pk}"
```

#### **Tenant Models (django-tenants)**
```python
# backend/tenants/models.py
from django.db import models
from django_tenants.models import TenantMixin, DomainMixin
from django.contrib.auth.models import AbstractUser
from core.models import BaseModel

class Client(TenantMixin):
    name = models.CharField(max_length=100)
    paid_until = models.DateField()
    on_trial = models.BooleanField(default=True)
    created_on = models.DateField(auto_now_add=True)
    
    auto_create_schema = True
    
    def __str__(self):
        return self.name

class Domain(DomainMixin):
    pass

class TenantUser(AbstractUser, BaseModel):
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='users')
    is_tenant_admin = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('username', 'tenant')
    
    def save(self, *args, **kwargs):
        if not self.pk and hasattr(self, 'tenant'):
            self.username = f"{self.username}@{self.tenant.id}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.username}@{self.tenant.name}"
```

#### **Role and Permission Models**
```python
# backend/tenants/models.py
class TenantRole(BaseModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='roles')
    permissions = models.ManyToManyField('TenantPermission', blank=True)
    
    class Meta:
        unique_together = ('name', 'tenant')
    
    def __str__(self):
        return f"{self.name} ({self.tenant.name})"

class TenantPermission(BaseModel):
    name = models.CharField(max_length=100)
    codename = models.CharField(max_length=100)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='permissions')
    
    class Meta:
        unique_together = ('codename', 'tenant')
    
    def __str__(self):
        return f"{self.name} ({self.tenant.name})"
```

### **Model Validation Rules**

#### **1. Tenant Isolation**
- **ALL** models must be tenant-aware
- **ALL** queries must filter by tenant
- **NEVER** create models without tenant relationship

#### **2. Naming Conventions**
- **Models**: PascalCase (e.g., `TenantUser`)
- **Fields**: snake_case (e.g., `is_tenant_admin`)
- **Related names**: descriptive (e.g., `related_name='users'`)

#### **3. Required Fields**
- **ALL** models must inherit from `BaseModel`
- **ALL** tenant models must have `tenant` field
- **ALL** models must have `__str__` method

#### **4. Database Constraints**
- **UNIQUE**: Use `unique_together` for tenant-scoped uniqueness
- **FOREIGN KEYS**: Always specify `on_delete` behavior
- **INDEXES**: Add indexes for frequently queried fields

### **View Patterns**

#### **API ViewSet Pattern**
```python
# tenants/views.py
class TenantUserViewSet(viewsets.ModelViewSet):
    serializer_class = TenantUserSerializer
    permission_classes = [IsAuthenticated, TenantPermission]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['is_active', 'is_tenant_admin']
    
    def get_queryset(self):
        return TenantUser.objects.filter(tenant=self.request.user.tenant)
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save()
        return Response({'status': 'activated'})
    
    def perform_create(self, serializer):
        serializer.save(tenant=self.request.user.tenant)
```

#### **Function-Based View Pattern**
```python
# tenants/views.py
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, TenantPermission])
def tenant_users(request):
    if request.method == 'GET':
        users = TenantUser.objects.filter(tenant=request.user.tenant)
        serializer = TenantUserSerializer(users, many=True)
        return Response(serializer.data)
    
    elif request.method == 'POST':
        serializer = TenantUserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(tenant=request.user.tenant)
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)
```

### **Serializer Patterns**

#### **Model Serializer Pattern**
```python
# tenants/serializers.py
class TenantUserSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)
    
    class Meta:
        model = TenantUser
        fields = ['id', 'username', 'email', 'is_active', 'tenant_name', 'created_at']
        read_only_fields = ['id', 'created_at']
    
    def validate_username(self, value):
        if TenantUser.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already exists")
        return value
```

#### **Nested Serializer Pattern**
```python
# tenants/serializers.py
class TenantRoleSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)
    user_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TenantRole
        fields = ['id', 'name', 'description', 'permissions', 'user_count']
    
    def get_user_count(self, obj):
        return obj.users.count()
```

### **Service Pattern**

#### **Service Layer Pattern**
```python
# tenants/services.py
class TenantService:
    @staticmethod
    def create_tenant(name: str, domain: str) -> Client:
        with transaction.atomic():
            tenant = Client.objects.create(name=name, paid_until='2025-12-31')
            tenant.domains.create(domain=domain, is_primary=True)
            return tenant
    
    @staticmethod
    def create_user_for_tenant(tenant: Client, user_data: dict) -> TenantUser:
        user = TenantUser.objects.create(
            username=user_data['username'],
            email=user_data['email'],
            tenant=tenant
        )
        user.set_password(user_data['password'])
        user.save()
        return user
```

### **Permission Pattern**

#### **Custom Permission Pattern**
```python
# tenants/permissions.py
class TenantPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        if hasattr(request, 'tenant'):
            if request.user.tenant != request.tenant:
                return False
        
        return True
    
    def has_object_permission(self, request, view, obj):
        if hasattr(obj, 'tenant'):
            return obj.tenant == request.user.tenant
        return True
```

---

## **⚛️ REACT/TYPESCRIPT STANDARDS**

### **File Structure**
```
frontend/tailadmin-custom/src/
├── components/
│   ├── common/
│   ├── forms/
│   └── layout/
├── contexts/
├── hooks/
├── services/
├── types/
└── utils/
```

### **Component Patterns**

#### **Functional Component Pattern**
```typescript
// src/components/common/Button.tsx
interface ButtonProps {
  children: React.ReactNode;
  variant?: 'primary' | 'secondary' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  disabled?: boolean;
  onClick?: () => void;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'primary',
  size = 'md',
  disabled = false,
  onClick
}) => {
  const baseClasses = 'px-4 py-2 rounded font-medium transition-colors';
  const variantClasses = {
    primary: 'bg-blue-600 text-white hover:bg-blue-700',
    secondary: 'bg-gray-200 text-gray-800 hover:bg-gray-300',
    danger: 'bg-red-600 text-white hover:bg-red-700'
  };
  
  return (
    <button
      className={`${baseClasses} ${variantClasses[variant]}`}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </button>
  );
};
```

#### **Form Component Pattern**
```typescript
// src/components/forms/LoginForm.tsx
interface LoginFormData {
  username: string;
  password: string;
}

export const LoginForm: React.FC = () => {
  const { register, handleSubmit, formState: { errors } } = useForm<LoginFormData>();
  const { login, loading } = useAuth();
  
  const onSubmit = async (data: LoginFormData) => {
    try {
      await login(data);
    } catch (error) {
      console.error('Login failed:', error);
    }
  };
  
  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div>
        <label htmlFor="username" className="block text-sm font-medium">
          Username
        </label>
        <input
          {...register('username', { required: 'Username is required' })}
          type="text"
          className="mt-1 block w-full rounded-md border-gray-300"
        />
        {errors.username && (
          <p className="text-red-600 text-sm mt-1">{errors.username.message}</p>
        )}
      </div>
      
      <button
        type="submit"
        disabled={loading}
        className="w-full bg-blue-600 text-white py-2 px-4 rounded"
      >
        {loading ? 'Logging in...' : 'Login'}
      </button>
    </form>
  );
};
```

### **Context Pattern**

#### **Auth Context Pattern**
```typescript
// src/contexts/AuthContext.tsx
interface AuthContextType {
  user: User | null;
  login: (credentials: LoginData) => Promise<void>;
  logout: () => void;
  loading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  
  const login = async (credentials: LoginData) => {
    setLoading(true);
    try {
      const response = await authService.login(credentials);
      setUser(response.user);
    } finally {
      setLoading(false);
    }
  };
  
  const logout = () => {
    setUser(null);
    authService.logout();
  };
  
  return (
    <AuthContext.Provider value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
};
```

### **Hook Pattern**

#### **Custom Hook Pattern**
```typescript
// src/hooks/useApi.ts
export const useApi = <T>(url: string) => {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const response = await apiService.get<T>(url);
        setData(response.data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred');
      } finally {
        setLoading(false);
      }
    };
    
    fetchData();
  }, [url]);
  
  return { data, loading, error };
};
```

### **Service Pattern**

#### **API Service Pattern**
```typescript
// src/services/api.ts
class ApiService {
  private baseURL: string;
  private token: string | null;
  
  constructor() {
    this.baseURL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';
    this.token = localStorage.getItem('token');
  }
  
  private getHeaders(): HeadersInit {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
    };
    
    if (this.token) {
      headers.Authorization = `Token ${this.token}`;
    }
    
    return headers;
  }
  
  async get<T>(endpoint: string): Promise<ApiResponse<T>> {
    const response = await fetch(`${this.baseURL}${endpoint}`, {
      headers: this.getHeaders(),
    });
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return response.json();
  }
  
  async post<T>(endpoint: string, data: any): Promise<ApiResponse<T>> {
    const response = await fetch(`${this.baseURL}${endpoint}`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify(data),
    });
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return response.json();
  }
}

export const apiService = new ApiService();
```

---

## **🔧 ERROR HANDLING PATTERNS**

### **Backend Error Handling**
```python
# core/exceptions.py
class BaseError(Exception):
    def __init__(self, message, code=None, details=None):
        self.message = message
        self.code = code
        self.details = details
        super().__init__(self.message)

def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None and isinstance(exc, BaseError):
        logger.error(f"Custom error: {exc.message}")
        response = Response({
            'error': exc.message,
            'code': exc.code,
            'type': exc.__class__.__name__
        }, status=status.HTTP_400_BAD_REQUEST)
    return response
```

### **Frontend Error Handling**
```typescript
// src/hooks/useApiError.ts
export const useApiError = () => {
  const [error, setError] = useState<ApiError | null>(null);
  
  const handleError = useCallback((error: any) => {
    if (error.response?.data) {
      setError({
        message: error.response.data.error || 'An error occurred',
        code: error.response.data.code || 'UNKNOWN_ERROR',
        type: error.response.data.type || 'ApiError',
      });
    } else {
      setError({
        message: error.message || 'An unexpected error occurred',
        code: 'UNKNOWN_ERROR',
        type: 'UnknownError',
      });
    }
  }, []);
  
  return { error, handleError, clearError: () => setError(null) };
};
```

---

## **🧪 TESTING PATTERNS**

### **Backend Testing**
```python
# tests/test_models.py
class TestTenantModels(TestCase):
    def setUp(self):
        self.tenant = Client.objects.create(name='Test Tenant', paid_until='2025-12-31')
    
    def test_tenant_creation(self):
        assert self.tenant.name == 'Test Tenant'
        assert self.tenant.on_trial == True
    
    def test_tenant_isolation(self):
        tenant2 = Client.objects.create(name='Test Tenant 2', paid_until='2025-12-31')
        user1 = TenantUser.objects.create(username='user1', tenant=self.tenant)
        user2 = TenantUser.objects.create(username='user2', tenant=tenant2)
        assert user1.tenant != user2.tenant
```

### **Frontend Testing**
```typescript
// tests/components/Button.test.tsx
describe('Button', () => {
  it('renders with default props', () => {
    render(<Button>Click me</Button>);
    const button = screen.getByRole('button', { name: /click me/i });
    expect(button).toBeInTheDocument();
  });

  it('handles click events', () => {
    const handleClick = jest.fn();
    render(<Button onClick={handleClick}>Click me</Button>);
    fireEvent.click(screen.getByRole('button'));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });
});
```

---

## **🔧 CODING STANDARDS VALIDATION**

### **Pre-Implementation Checks**
```bash
# Check code style
python manage.py check
flake8 backend/
black --check backend/

# Check TypeScript
npm run lint
npm run type-check
```

### **Post-Implementation Validation**
```bash
# Run tests
python manage.py test
npm run test

# Check coverage
coverage run --source='.' manage.py test
coverage report
```

### **Coding Standards Best Practices**

#### **Code Organization**
- Group related functionality together
- Use clear, descriptive names
- Keep functions and classes focused
- Follow the single responsibility principle

#### **Documentation**
- Write clear docstrings for functions and classes
- Use type hints consistently
- Document complex business logic
- Keep comments up to date

#### **Error Handling**
- Handle errors gracefully
- Log errors appropriately
- Provide meaningful error messages
- Use custom exceptions for business logic

This coding standards document ensures consistent, maintainable code across the entire project. 