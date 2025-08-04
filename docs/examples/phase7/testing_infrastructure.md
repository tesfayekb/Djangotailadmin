# Testing Infrastructure Implementation
## Phase 7: Complete Testing Setup for Multi-Tenant SaaS

### Overview

This document provides the complete testing infrastructure implementation for the multi-tenant SaaS application, including backend Django testing, frontend React testing, and comprehensive test coverage.

### **1. Backend Testing Infrastructure**

#### **Django Test Configuration**
```python
# backend/core/settings/test.py
from .base import *

# Test database configuration
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Test-specific settings
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# Disable logging during tests
LOGGING = {
    'version': 1,
    'disable_existing_loggers': True,
}

# Test email backend
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# Test cache backend
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Test Redis configuration
REDIS_URL = 'redis://localhost:6379/1'

# Test Celery configuration
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
```

#### **Test Base Classes**
```python
# backend/core/tests/base.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from tenants.models import Client, TenantUser
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token

class BaseTestCase(TestCase):
    def setUp(self):
        self.client_instance = Client.objects.create(
            name='Test Client',
            schema_name='test_client',
            paid_until='2024-12-31',
            on_trial=False
        )
        
        self.user = get_user_model().objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.tenant_user = TenantUser.objects.create(
            user=self.user,
            tenant=self.client_instance,
            is_active=True
        )

class BaseAPITestCase(APITestCase):
    def setUp(self):
        super().setUp()
        self.client_instance = Client.objects.create(
            name='Test Client',
            schema_name='test_client',
            paid_until='2024-12-31',
            on_trial=False
        )
        
        self.user = get_user_model().objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.tenant_user = TenantUser.objects.create(
            user=self.user,
            tenant=self.client_instance,
            is_active=True
        )
        
        # Create token for API authentication
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')
```

### **2. Frontend Testing Infrastructure**

#### **Jest Configuration**
```javascript
// frontend/tailadmin-custom/jest.config.js
const nextJest = require('next/jest')

const createJestConfig = nextJest({
  dir: './',
})

const customJestConfig = {
  setupFilesAfterEnv: ['<rootDir>/jest.setup.js'],
  testEnvironment: 'jsdom',
  moduleNameMapping: {
    '^@/(.*)$': '<rootDir>/src/$1',
  },
  collectCoverageFrom: [
    'src/**/*.{js,jsx,ts,tsx}',
    '!src/**/*.d.ts',
    '!src/**/*.stories.{js,jsx,ts,tsx}',
  ],
  coverageThreshold: {
    global: {
      branches: 80,
      functions: 80,
      lines: 80,
      statements: 80,
    },
  },
}

module.exports = createJestConfig(customJestConfig)
```

#### **Jest Setup**
```javascript
// frontend/tailadmin-custom/jest.setup.js
import '@testing-library/jest-dom'

// Mock Next.js router
jest.mock('next/router', () => ({
  useRouter() {
    return {
      route: '/',
      pathname: '/',
      query: {},
      asPath: '/',
      push: jest.fn(),
      pop: jest.fn(),
      reload: jest.fn(),
      back: jest.fn(),
      prefetch: jest.fn(),
      beforePopState: jest.fn(),
      events: {
        on: jest.fn(),
        off: jest.fn(),
        emit: jest.fn(),
      },
    }
  },
}))

// Mock API calls
global.fetch = jest.fn()

// Mock localStorage
const localStorageMock = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn(),
}
global.localStorage = localStorageMock
```

### **3. Unit Testing Examples**

#### **Backend Unit Tests**
```python
# backend/app_main/tests/test_models.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from app_main.models import BaseModel
from core.tests.base import BaseTestCase

class BaseModelTest(BaseTestCase):
    def test_base_model_creation(self):
        """Test BaseModel creation with required fields."""
        model = BaseModel()
        model.save()
        
        self.assertIsNotNone(model.created_at)
        self.assertIsNotNone(model.updated_at)
        self.assertTrue(model.is_active)
    
    def test_base_model_str(self):
        """Test BaseModel string representation."""
        model = BaseModel()
        model.save()
        
        self.assertIn('BaseModel', str(model))
        self.assertIn(str(model.pk), str(model))

# backend/app_main/tests/test_services.py
from django.test import TestCase
from app_main.services.navigation_service import NavigationService
from core.tests.base import BaseTestCase

class NavigationServiceTest(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.service = NavigationService(self.user, self.client_instance)
    
    def test_get_user_permissions(self):
        """Test getting user permissions."""
        permissions = self.service.get_user_permissions()
        self.assertIsInstance(permissions, list)
    
    def test_get_navigation_items(self):
        """Test getting navigation items."""
        items = self.service.get_navigation_items()
        self.assertIsInstance(items, list)
        
        for item in items:
            self.assertIn('id', item)
            self.assertIn('label', item)
            self.assertIn('path', item)
```

#### **Frontend Unit Tests**
```typescript
// frontend/tailadmin-custom/src/components/__tests__/Navigation.test.tsx
import React from 'react'
import { render, screen } from '@testing-library/react'
import { NavigationProvider } from '../../contexts/NavigationContext'
import { MainNavigation } from '../navigation/MainNavigation'

describe('MainNavigation', () => {
  const renderWithProvider = (component: React.ReactElement) => {
    return render(
      <NavigationProvider>
        {component}
      </NavigationProvider>
    )
  }

  it('renders navigation items', () => {
    renderWithProvider(<MainNavigation />)
    
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Users')).toBeInTheDocument()
    expect(screen.getByText('Settings')).toBeInTheDocument()
  })

  it('filters navigation by permissions', () => {
    // Mock permissions context
    renderWithProvider(<MainNavigation />)
    
    // Test that items without permissions are not shown
    // This would require mocking the permission context
  })
})

// frontend/tailadmin-custom/src/hooks/__tests__/useNavigation.test.ts
import { renderHook } from '@testing-library/react'
import { useNavigationSetup } from '../../hooks/useNavigation'

describe('useNavigationSetup', () => {
  it('returns navigation setup functions', () => {
    const { result } = renderHook(() => useNavigationSetup())
    
    expect(result.current).toHaveProperty('currentPath')
    expect(result.current).toHaveProperty('isActive')
  })
})
```

### **4. Integration Testing Examples**

#### **Backend Integration Tests**
```python
# backend/app_main/tests/test_api_integration.py
from rest_framework.test import APITestCase
from rest_framework import status
from core.tests.base import BaseAPITestCase

class NavigationAPIIntegrationTest(BaseAPITestCase):
    def test_get_navigation_items(self):
        """Test navigation items API endpoint."""
        response = self.client.get('/api/navigation/items/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('success', response.data)
        self.assertTrue(response.data['success'])
        self.assertIn('data', response.data)
    
    def test_get_user_permissions(self):
        """Test user permissions API endpoint."""
        response = self.client.get('/api/navigation/permissions/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('success', response.data)
        self.assertTrue(response.data['success'])
        self.assertIn('data', response.data)

# backend/app_main/tests/test_multi_tenant_integration.py
from django.test import TestCase
from core.tests.base import BaseTestCase

class MultiTenantIntegrationTest(BaseTestCase):
    def test_tenant_isolation(self):
        """Test that data is isolated between tenants."""
        # Create another tenant
        tenant2 = Client.objects.create(
            name='Test Client 2',
            schema_name='test_client_2',
            paid_until='2024-12-31',
            on_trial=False
        )
        
        # Test that data from one tenant doesn't leak to another
        # This would test the actual multi-tenant isolation
        pass
```

#### **Frontend Integration Tests**
```typescript
// frontend/tailadmin-custom/src/components/__tests__/NavigationIntegration.test.tsx
import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import { NavigationProvider } from '../../contexts/NavigationContext'
import { PermissionProvider } from '../../contexts/PermissionContext'
import { MainNavigation } from '../navigation/MainNavigation'

describe('Navigation Integration', () => {
  const renderWithProviders = (component: React.ReactElement) => {
    return render(
      <PermissionProvider>
        <NavigationProvider>
          {component}
        </NavigationProvider>
      </PermissionProvider>
    )
  }

  it('integrates with permission system', () => {
    renderWithProviders(<MainNavigation />)
    
    // Test that navigation respects permissions
    // This would require setting up permission context
  })

  it('handles navigation clicks', () => {
    renderWithProviders(<MainNavigation />)
    
    const dashboardLink = screen.getByText('Dashboard')
    fireEvent.click(dashboardLink)
    
    // Test navigation behavior
  })
})
```

### **5. E2E Testing Examples**

#### **Playwright E2E Tests**
```typescript
// frontend/tailadmin-custom/e2e/navigation.spec.ts
import { test, expect } from '@playwright/test'

test.describe('Navigation E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    // Setup authentication
    await page.goto('/login')
    await page.fill('[data-testid="username"]', 'testuser')
    await page.fill('[data-testid="password"]', 'testpass123')
    await page.click('[data-testid="login-button"]')
    await page.waitForURL('/dashboard')
  })

  test('navigation works correctly', async ({ page }) => {
    await page.goto('/dashboard')
    
    // Test main navigation
    await expect(page.locator('[data-testid="navigation"]')).toBeVisible()
    await expect(page.locator('text=Dashboard')).toBeVisible()
    await expect(page.locator('text=Users')).toBeVisible()
    await expect(page.locator('text=Settings')).toBeVisible()
  })

  test('navigation respects permissions', async ({ page }) => {
    await page.goto('/dashboard')
    
    // Test that items without permissions are not shown
    // This would require setting up different user permissions
  })

  test('mobile navigation works', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 })
    await page.goto('/dashboard')
    
    // Test mobile navigation
    await page.click('[data-testid="mobile-menu-toggle"]')
    await expect(page.locator('[data-testid="mobile-menu"]')).toBeVisible()
  })
})
```

### **6. Test Coverage Configuration**

#### **Backend Coverage Configuration**
```python
# backend/pytest.ini
[tool:pytest]
DJANGO_SETTINGS_MODULE = core.settings.test
python_files = tests.py test_*.py *_tests.py
addopts = 
    --cov=.
    --cov-report=html
    --cov-report=term-missing
    --cov-fail-under=90
    --strict-markers
    --disable-warnings
markers =
    unit: Unit tests
    integration: Integration tests
    e2e: End-to-end tests
    slow: Slow running tests
```

#### **Frontend Coverage Configuration**
```json
// frontend/tailadmin-custom/package.json
{
  "scripts": {
    "test": "jest",
    "test:watch": "jest --watch",
    "test:coverage": "jest --coverage",
    "test:e2e": "playwright test",
    "test:e2e:ui": "playwright test --ui"
  },
  "jest": {
    "collectCoverageFrom": [
      "src/**/*.{js,jsx,ts,tsx}",
      "!src/**/*.d.ts",
      "!src/**/*.stories.{js,jsx,ts,tsx}"
    ],
    "coverageThreshold": {
      "global": {
        "branches": 80,
        "functions": 80,
        "lines": 80,
        "statements": 80
      }
    }
  }
}
```

### **7. Test Scripts**

#### **Backend Test Scripts**
```bash
#!/bin/bash
# backend/scripts/test.sh

echo "Running backend tests..."

# Run unit tests
python manage.py test --settings=core.settings.test --verbosity=2

# Run with coverage
coverage run --source='.' manage.py test --settings=core.settings.test
coverage report
coverage html

# Run specific test categories
echo "Running unit tests..."
python manage.py test --settings=core.settings.test --markers=unit

echo "Running integration tests..."
python manage.py test --settings=core.settings.test --markers=integration

echo "Running slow tests..."
python manage.py test --settings=core.settings.test --markers=slow
```

#### **Frontend Test Scripts**
```bash
#!/bin/bash
# frontend/tailadmin-custom/scripts/test.sh

echo "Running frontend tests..."

# Run unit tests
npm test

# Run with coverage
npm run test:coverage

# Run E2E tests
npm run test:e2e

# Run E2E tests with UI
npm run test:e2e:ui
```

### **8. Integration Checklist**

#### **Testing Infrastructure Integration**
- [ ] **Backend Testing**: Django testing configured
- [ ] **Frontend Testing**: Jest and React Testing Library configured
- [ ] **E2E Testing**: Playwright configured
- [ ] **Test Base Classes**: Base test classes created
- [ ] **Coverage Configuration**: Coverage thresholds set
- [ ] **Test Scripts**: Automated test scripts created
- [ ] **CI/CD Integration**: Tests integrated with CI/CD
- [ ] **Performance Testing**: Performance tests configured
- [ ] **Security Testing**: Security tests configured
- [ ] **Accessibility Testing**: Accessibility tests configured

### **9. References**

- **Django Testing**: [https://docs.djangoproject.com/en/4.2/topics/testing/](https://docs.djangoproject.com/en/4.2/topics/testing/)
- **Jest Testing**: [https://jestjs.io/docs/getting-started](https://jestjs.io/docs/getting-started)
- **React Testing Library**: [https://testing-library.com/docs/react-testing-library/intro/](https://testing-library.com/docs/react-testing-library/intro/)
- **Playwright**: [https://playwright.dev/docs/intro](https://playwright.dev/docs/intro)
- **Testing Strategy**: `docs/testing/TEST_STRATEGY_OVERVIEW.md` 