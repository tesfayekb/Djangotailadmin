# API Documentation Implementation
## Phase 9: Complete API Documentation System

### Overview

This document provides the complete API documentation implementation for the multi-tenant SaaS application, including comprehensive API reference, examples, and testing tools.

### **1. API Documentation Structure**

#### **API Documentation Organization**
```
docs/api/
├── authentication/
│   ├── login.md
│   ├── logout.md
│   ├── refresh.md
│   └── register.md
├── users/
│   ├── list.md
│   ├── detail.md
│   ├── create.md
│   └── update.md
├── tenants/
│   ├── list.md
│   ├── detail.md
│   ├── create.md
│   └── update.md
├── permissions/
│   ├── list.md
│   ├── detail.md
│   ├── assign.md
│   └── revoke.md
└── examples/
    ├── curl-examples.md
    ├── python-examples.md
    ├── javascript-examples.md
    └── postman-collection.json
```

### **2. OpenAPI Schema Generation**

#### **Django REST Framework Schema**
```python
# backend/core/settings/api_documentation.py
from drf_spectacular.settings import spectacular_settings

# API Documentation Settings
SPECTACULAR_SETTINGS = {
    'TITLE': 'Multi-Tenant SaaS API',
    'DESCRIPTION': '''
    # Multi-Tenant SaaS API Documentation
    
    This API provides comprehensive functionality for managing a multi-tenant SaaS application.
    
    ## Features
    - **Multi-tenant Architecture**: Complete tenant isolation
    - **RBAC System**: Role-based access control
    - **JWT Authentication**: Secure token-based authentication
    - **Permission Management**: Granular permission system
    
    ## Authentication
    All API endpoints require authentication using JWT tokens.
    
    ## Rate Limiting
    API requests are rate-limited to ensure fair usage.
    
    ## Error Handling
    All errors return consistent JSON responses with appropriate HTTP status codes.
    ''',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'COMPONENT_SPLIT_REQUEST': True,
    'SCHEMA_PATH_PREFIX': '/api/',
    'TAGS': [
        {
            'name': 'authentication',
            'description': 'Authentication and authorization endpoints'
        },
        {
            'name': 'users',
            'description': 'User management endpoints'
        },
        {
            'name': 'tenants',
            'description': 'Tenant management endpoints'
        },
        {
            'name': 'permissions',
            'description': 'Permission and role management'
        },
        {
            'name': 'dashboard',
            'description': 'Dashboard and analytics endpoints'
        }
    ],
    'SECURITY': [
        {'Bearer': []}
    ],
    'SWAGGER_UI_SETTINGS': {
        'persistAuthorization': True,
        'displayRequestDuration': True,
        'docExpansion': 'none',
        'filter': True,
        'showExtensions': True,
        'showCommonExtensions': True,
    },
    'REDOC_UI_SETTINGS': {
        'hideDownloadButton': True,
        'hideHostname': True,
        'hideLoading': True,
        'noAutoAuth': True,
        'pathInMiddlePanel': True,
        'requiredPropsFirst': True,
        'scrollYOffset': 50,
        'showExtensions': True,
        'sortPropsAlphabetically': True,
    }
}
```

#### **API View Documentation**
```python
# backend/app_main/views/api_views.py
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from rest_framework.decorators import action
from rest_framework.response import Response

class UserViewSet(viewsets.ModelViewSet):
    """
    User management API endpoints.
    
    Provides CRUD operations for user management with multi-tenant support.
    """
    
    @extend_schema(
        summary="List users",
        description="Retrieve a list of users for the current tenant",
        parameters=[
            OpenApiParameter(
                name='search',
                type=str,
                description='Search users by username or email'
            ),
            OpenApiParameter(
                name='role',
                type=str,
                description='Filter users by role'
            ),
            OpenApiParameter(
                name='is_active',
                type=bool,
                description='Filter by active status'
            )
        ],
        responses={
            200: UserSerializer(many=True),
            401: 'Unauthorized',
            403: 'Forbidden'
        },
        examples=[
            OpenApiExample(
                'Success Response',
                value={
                    'count': 10,
                    'next': 'http://api.example.com/users/?page=2',
                    'previous': None,
                    'results': [
                        {
                            'id': 1,
                            'username': 'john_doe',
                            'email': 'john@example.com',
                            'first_name': 'John',
                            'last_name': 'Doe',
                            'is_active': True,
                            'date_joined': '2024-01-01T00:00:00Z'
                        }
                    ]
                }
            )
        ]
    )
    def list(self, request):
        """List users with filtering and pagination."""
        queryset = self.get_queryset()
        
        # Apply filters
        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(email__icontains=search)
            )
        
        role = request.query_params.get('role')
        if role:
            queryset = queryset.filter(roles__name=role)
        
        is_active = request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        # Paginate results
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Create user",
        description="Create a new user in the current tenant",
        request=UserCreateSerializer,
        responses={
            201: UserSerializer,
            400: 'Bad Request',
            401: 'Unauthorized',
            403: 'Forbidden'
        },
        examples=[
            OpenApiExample(
                'Create User Request',
                value={
                    'username': 'new_user',
                    'email': 'newuser@example.com',
                    'password': 'secure_password123',
                    'first_name': 'New',
                    'last_name': 'User',
                    'roles': [1, 2]
                }
            )
        ]
    )
    def create(self, request):
        """Create a new user."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Assign to current tenant
        TenantUser.objects.create(
            user=user,
            tenant=request.tenant,
            is_active=True
        )
        
        return Response(serializer.data, status=201)
    
    @extend_schema(
        summary="Get user profile",
        description="Retrieve the current user's profile information",
        responses={
            200: UserProfileSerializer,
            401: 'Unauthorized'
        }
    )
    @action(detail=False, methods=['get'])
    def profile(self, request):
        """Get current user profile."""
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Update user profile",
        description="Update the current user's profile information",
        request=UserProfileUpdateSerializer,
        responses={
            200: UserProfileSerializer,
            400: 'Bad Request',
            401: 'Unauthorized'
        }
    )
    @action(detail=False, methods=['put', 'patch'])
    def update_profile(self, request):
        """Update current user profile."""
        serializer = UserProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
```

### **3. API Testing Tools**

#### **Postman Collection**
```json
{
  "info": {
    "name": "Multi-Tenant SaaS API",
    "description": "Complete API collection for the multi-tenant SaaS application",
    "version": "1.0.0",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "variable": [
    {
      "key": "base_url",
      "value": "https://api.yourapp.com",
      "type": "string"
    },
    {
      "key": "access_token",
      "value": "",
      "type": "string"
    },
    {
      "key": "refresh_token",
      "value": "",
      "type": "string"
    }
  ],
  "auth": {
    "type": "bearer",
    "bearer": [
      {
        "key": "token",
        "value": "{{access_token}}",
        "type": "string"
      }
    ]
  },
  "item": [
    {
      "name": "Authentication",
      "item": [
        {
          "name": "Login",
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Content-Type",
                "value": "application/json"
              }
            ],
            "body": {
              "mode": "raw",
              "raw": "{\n  \"username\": \"admin@example.com\",\n  \"password\": \"password123\"\n}"
            },
            "url": {
              "raw": "{{base_url}}/api/auth/login/",
              "host": ["{{base_url}}"],
              "path": ["api", "auth", "login", ""]
            }
          },
          "response": []
        },
        {
          "name": "Refresh Token",
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Content-Type",
                "value": "application/json"
              }
            ],
            "body": {
              "mode": "raw",
              "raw": "{\n  \"refresh\": \"{{refresh_token}}\"\n}"
            },
            "url": {
              "raw": "{{base_url}}/api/auth/refresh/",
              "host": ["{{base_url}}"],
              "path": ["api", "auth", "refresh", ""]
            }
          },
          "response": []
        }
      ]
    },
    {
      "name": "Users",
      "item": [
        {
          "name": "List Users",
          "request": {
            "method": "GET",
            "header": [],
            "url": {
              "raw": "{{base_url}}/api/users/",
              "host": ["{{base_url}}"],
              "path": ["api", "users", ""]
            }
          },
          "response": []
        },
        {
          "name": "Create User",
          "request": {
            "method": "POST",
            "header": [
              {
                "key": "Content-Type",
                "value": "application/json"
              }
            ],
            "body": {
              "mode": "raw",
              "raw": "{\n  \"username\": \"newuser\",\n  \"email\": \"newuser@example.com\",\n  \"password\": \"password123\",\n  \"first_name\": \"New\",\n  \"last_name\": \"User\",\n  \"roles\": [1]\n}"
            },
            "url": {
              "raw": "{{base_url}}/api/users/",
              "host": ["{{base_url}}"],
              "path": ["api", "users", ""]
            }
          },
          "response": []
        }
      ]
    }
  ]
}
```

#### **API Testing Scripts**
```python
# scripts/test_api.py
import requests
import json
import os
from typing import Dict, Any

class APITester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.access_token = None
        self.refresh_token = None
    
    def login(self, username: str, password: str) -> bool:
        """Login and get access token."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/auth/login/",
                json={
                    "username": username,
                    "password": password
                }
            )
            response.raise_for_status()
            
            data = response.json()
            self.access_token = data['access']
            self.refresh_token = data['refresh']
            
            # Set authorization header
            self.session.headers.update({
                'Authorization': f'Bearer {self.access_token}'
            })
            
            print(f"✅ Login successful for {username}")
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Login failed: {e}")
            return False
    
    def test_endpoint(self, method: str, endpoint: str, data: Dict[str, Any] = None) -> bool:
        """Test an API endpoint."""
        try:
            url = f"{self.base_url}{endpoint}"
            
            if method.upper() == 'GET':
                response = self.session.get(url)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=data)
            elif method.upper() == 'PUT':
                response = self.session.put(url, json=data)
            elif method.upper() == 'DELETE':
                response = self.session.delete(url)
            else:
                print(f"❌ Unsupported method: {method}")
                return False
            
            response.raise_for_status()
            print(f"✅ {method} {endpoint} - Status: {response.status_code}")
            
            if response.content:
                try:
                    result = response.json()
                    print(f"   Response: {json.dumps(result, indent=2)}")
                except json.JSONDecodeError:
                    print(f"   Response: {response.text}")
            
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"❌ {method} {endpoint} failed: {e}")
            return False
    
    def run_tests(self):
        """Run comprehensive API tests."""
        print("🚀 Starting API tests...")
        
        # Test authentication
        if not self.login("admin@example.com", "password123"):
            return
        
        # Test user endpoints
        self.test_endpoint('GET', '/api/users/')
        self.test_endpoint('GET', '/api/users/profile/')
        
        # Test tenant endpoints
        self.test_endpoint('GET', '/api/tenants/')
        
        # Test permission endpoints
        self.test_endpoint('GET', '/api/permissions/')
        
        print("✅ API tests completed!")

if __name__ == "__main__":
    base_url = os.getenv('API_BASE_URL', 'http://localhost:8000')
    tester = APITester(base_url)
    tester.run_tests()
```

### **4. API Documentation Examples**

#### **cURL Examples**
```bash
#!/bin/bash
# api_examples.sh

BASE_URL="https://api.yourapp.com"
ACCESS_TOKEN="your_access_token_here"

echo "🔐 Authentication Examples"
echo "========================"

# Login
echo "Login:"
curl -X POST "${BASE_URL}/api/auth/login/" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin@example.com",
    "password": "password123"
  }'

echo -e "\n\n👥 User Management Examples"
echo "============================"

# List users
echo "List users:"
curl -X GET "${BASE_URL}/api/users/" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}"

# Create user
echo "Create user:"
curl -X POST "${BASE_URL}/api/users/" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "newuser",
    "email": "newuser@example.com",
    "password": "password123",
    "first_name": "New",
    "last_name": "User",
    "roles": [1]
  }'

echo -e "\n\n🏢 Tenant Management Examples"
echo "=============================="

# List tenants
echo "List tenants:"
curl -X GET "${BASE_URL}/api/tenants/" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}"

# Create tenant
echo "Create tenant:"
curl -X POST "${BASE_URL}/api/tenants/" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "New Company",
    "schema_name": "new_company",
    "paid_until": "2024-12-31",
    "on_trial": false
  }'

echo -e "\n\n🔐 Permission Management Examples"
echo "=================================="

# List permissions
echo "List permissions:"
curl -X GET "${BASE_URL}/api/permissions/" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}"

# Assign permission
echo "Assign permission:"
curl -X POST "${BASE_URL}/api/permissions/assign/" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "permission_id": 1
  }'
```

### **5. Integration Checklist**

#### **API Documentation Integration**
- [ ] **OpenAPI Schema**: Complete OpenAPI schema generated
- [ ] **Swagger UI**: Interactive API documentation
- [ ] **ReDoc**: Alternative API documentation
- [ ] **Examples**: Comprehensive API examples
- [ ] **Testing Tools**: API testing tools provided
- [ ] **Error Documentation**: Error responses documented
- [ ] **Authentication**: Authentication documentation
- [ ] **Rate Limiting**: Rate limiting documentation

### **6. References**

- **DRF Spectacular**: [https://drf-spectacular.readthedocs.io/](https://drf-spectacular.readthedocs.io/)
- **OpenAPI Specification**: [https://swagger.io/specification/](https://swagger.io/specification/)
- **Postman Documentation**: [https://learning.postman.com/](https://learning.postman.com/)
- **cURL Documentation**: [https://curl.se/docs/](https://curl.se/docs/) 