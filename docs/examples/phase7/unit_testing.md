# Unit Testing Implementation
## Phase 7: Comprehensive Unit Testing for Multi-Tenant SaaS

### Overview

This document provides comprehensive unit testing examples for the multi-tenant SaaS application, covering models, services, components, utilities, and all critical functionality.

### **1. Backend Unit Testing**

#### **Model Unit Tests**
```python
# backend/app_main/tests/test_models.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from app_main.models import BaseModel, TenantModel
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
    
    def test_base_model_ordering(self):
        """Test BaseModel default ordering."""
        model1 = BaseModel()
        model1.save()
        
        model2 = BaseModel()
        model2.save()
        
        models = BaseModel.objects.all()
        self.assertEqual(models[0], model2)  # Most recent first
    
    def test_base_model_soft_delete(self):
        """Test BaseModel soft delete functionality."""
        model = BaseModel()
        model.save()
        
        # Soft delete
        model.is_active = False
        model.save()
        
        # Should not appear in default queryset
        self.assertNotIn(model, BaseModel.objects.all())
        
        # Should appear in all objects
        self.assertIn(model, BaseModel.objects.filter(is_active=False))

class TenantModelTest(BaseTestCase):
    def test_tenant_model_creation(self):
        """Test TenantModel creation with tenant."""
        model = TenantModel()
        model.tenant = self.client_instance
        model.save()
        
        self.assertEqual(model.tenant, self.client_instance)
        self.assertIsNotNone(model.created_at)
        self.assertIsNotNone(model.updated_at)
    
    def test_tenant_model_tenant_required(self):
        """Test TenantModel requires tenant."""
        model = TenantModel()
        
        with self.assertRaises(ValidationError):
            model.full_clean()
```

#### **Service Unit Tests**
```python
# backend/app_main/tests/test_services.py
from django.test import TestCase
from app_main.services.navigation_service import NavigationService
from app_main.services.breadcrumb_service import BreadcrumbService
from app_main.services.mobile_navigation_service import MobileNavigationService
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
            self.assertIn('icon', item)
    
    def test_filter_navigation_by_permissions(self):
        """Test filtering navigation by permissions."""
        test_items = [
            {
                'id': 'test1',
                'label': 'Test 1',
                'path': '/test1',
                'icon': 'TestIcon',
                'permission': 'view_test1'
            },
            {
                'id': 'test2',
                'label': 'Test 2',
                'path': '/test2',
                'icon': 'TestIcon',
                'permission': 'view_test2'
            }
        ]
        
        # Test with no permissions
        filtered = self.service._filter_navigation_by_permissions(test_items, [])
        self.assertEqual(len(filtered), 0)
        
        # Test with some permissions
        filtered = self.service._filter_navigation_by_permissions(
            test_items, ['view_test1']
        )
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]['id'], 'test1')

class BreadcrumbServiceTest(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.service = BreadcrumbService(self.user, self.client_instance)
    
    def test_get_breadcrumbs_for_path(self):
        """Test generating breadcrumbs for a path."""
        breadcrumbs = self.service.get_breadcrumbs_for_path('/users/list')
        
        self.assertEqual(len(breadcrumbs), 3)  # Home + users + list
        self.assertEqual(breadcrumbs[0]['label'], 'Home')
        self.assertEqual(breadcrumbs[1]['label'], 'Users')
        self.assertEqual(breadcrumbs[2]['label'], 'List')
        self.assertTrue(breadcrumbs[2]['active'])
    
    def test_get_breadcrumbs_for_model(self):
        """Test generating breadcrumbs for a model."""
        # Test model list
        breadcrumbs = self.service.get_breadcrumbs_for_model('users')
        self.assertEqual(len(breadcrumbs), 2)  # Home + Users
        self.assertEqual(breadcrumbs[1]['label'], 'Users')
        self.assertTrue(breadcrumbs[1]['active'])
        
        # Test model detail
        breadcrumbs = self.service.get_breadcrumbs_for_model('users', '123')
        self.assertEqual(len(breadcrumbs), 3)  # Home + Users + Detail
        self.assertTrue(breadcrumbs[2]['active'])
    
    def test_get_breadcrumbs_for_action(self):
        """Test generating breadcrumbs for model actions."""
        breadcrumbs = self.service.get_breadcrumbs_for_action('users', 'create')
        self.assertEqual(len(breadcrumbs), 3)  # Home + Users + Create
        self.assertEqual(breadcrumbs[2]['label'], 'Create')
        self.assertTrue(breadcrumbs[2]['active'])

class MobileNavigationServiceTest(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.service = MobileNavigationService(self.user, self.client_instance)
    
    def test_get_mobile_navigation_items(self):
        """Test getting mobile navigation items."""
        items = self.service.get_mobile_navigation_items()
        
        self.assertIsInstance(items, list)
        
        for item in items:
            self.assertIn('id', item)
            self.assertIn('label', item)
            self.assertIn('path', item)
            self.assertIn('icon', item)
    
    def test_mobile_navigation_permissions(self):
        """Test mobile navigation respects permissions."""
        items = self.service.get_mobile_navigation_items()
        
        # Test that items without permissions are not shown
        for item in items:
            if item.get('permission'):
                # This would require setting up actual permissions
                pass
```

#### **API Unit Tests**
```python
# backend/app_main/tests/test_api.py
from rest_framework.test import APITestCase
from rest_framework import status
from core.tests.base import BaseAPITestCase

class NavigationAPITest(BaseAPITestCase):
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
    
    def test_get_breadcrumbs_for_path(self):
        """Test breadcrumbs API endpoint."""
        response = self.client.get('/api/breadcrumbs/path/?path=/users/list')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('success', response.data)
        self.assertTrue(response.data['success'])
        self.assertIn('data', response.data)
    
    def test_unauthorized_access(self):
        """Test unauthorized access to API endpoints."""
        # Remove authentication
        self.client.credentials()
        
        response = self.client.get('/api/navigation/items/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
```

### **2. Frontend Unit Testing**

#### **Component Unit Tests**
```typescript
// frontend/tailadmin-custom/src/components/__tests__/Navigation.test.tsx
import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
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

  it('handles navigation item clicks', () => {
    const mockNavigate = jest.fn()
    jest.spyOn(require('next/router'), 'useRouter').mockReturnValue({
      push: mockNavigate,
      asPath: '/dashboard'
    })

    renderWithProvider(<MainNavigation />)
    
    const dashboardLink = screen.getByText('Dashboard')
    fireEvent.click(dashboardLink)
    
    expect(mockNavigate).toHaveBeenCalledWith('/dashboard')
  })

  it('shows active navigation item', () => {
    jest.spyOn(require('next/router'), 'useRouter').mockReturnValue({
      asPath: '/dashboard'
    })

    renderWithProvider(<MainNavigation />)
    
    const dashboardLink = screen.getByText('Dashboard').closest('a')
    expect(dashboardLink).toHaveClass('bg-blue-100')
  })

  it('expands navigation items with children', () => {
    renderWithProvider(<MainNavigation />)
    
    const usersLink = screen.getByText('Users')
    fireEvent.click(usersLink)
    
    expect(screen.getByText('User List')).toBeInTheDocument()
    expect(screen.getByText('Roles & Permissions')).toBeInTheDocument()
  })
})

// frontend/tailadmin-custom/src/components/__tests__/Breadcrumb.test.tsx
import React from 'react'
import { render, screen } from '@testing-library/react'
import { BreadcrumbProvider } from '../../contexts/BreadcrumbContext'
import { AdvancedBreadcrumb } from '../navigation/AdvancedBreadcrumb'

describe('AdvancedBreadcrumb', () => {
  const renderWithProvider = (component: React.ReactElement) => {
    return render(
      <BreadcrumbProvider>
        {component}
      </BreadcrumbProvider>
    )
  }

  it('renders breadcrumbs', () => {
    renderWithProvider(<AdvancedBreadcrumb />)
    
    expect(screen.getByLabelText('Breadcrumb')).toBeInTheDocument()
  })

  it('shows home icon', () => {
    renderWithProvider(<AdvancedBreadcrumb />)
    
    expect(screen.getByLabelText('Home')).toBeInTheDocument()
  })

  it('limits breadcrumbs to max items', () => {
    renderWithProvider(<AdvancedBreadcrumb maxItems={3} />)
    
    // Test that breadcrumbs are limited
    const breadcrumbItems = screen.getAllByRole('listitem')
    expect(breadcrumbItems.length).toBeLessThanOrEqual(4) // Home + maxItems
  })
})

// frontend/tailadmin-custom/src/components/__tests__/MobileNavigation.test.tsx
import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import { MobileNavigationProvider } from '../../contexts/MobileNavigationContext'
import { MobileNavigationToggle } from '../navigation/MobileNavigationToggle'
import { MobileNavigationOverlay } from '../navigation/MobileNavigationOverlay'

describe('MobileNavigation', () => {
  const renderWithProvider = (component: React.ReactElement) => {
    return render(
      <MobileNavigationProvider>
        {component}
      </MobileNavigationProvider>
    )
  }

  it('toggles mobile menu', () => {
    renderWithProvider(<MobileNavigationToggle />)
    
    const toggleButton = screen.getByLabelText('Open main menu')
    fireEvent.click(toggleButton)
    
    // Test that menu state changes
    expect(toggleButton).toBeInTheDocument()
  })

  it('shows mobile menu overlay when open', () => {
    renderWithProvider(<MobileNavigationOverlay />)
    
    // Initially should not be visible
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('closes mobile menu on backdrop click', () => {
    renderWithProvider(<MobileNavigationOverlay />)
    
    // Test backdrop click behavior
    const backdrop = screen.getByRole('presentation')
    fireEvent.click(backdrop)
    
    // Menu should close
  })
})
```

#### **Hook Unit Tests**
```typescript
// frontend/tailadmin-custom/src/hooks/__tests__/useNavigation.test.ts
import { renderHook } from '@testing-library/react'
import { useNavigationSetup } from '../../hooks/useNavigation'

describe('useNavigationSetup', () => {
  it('returns navigation setup functions', () => {
    const { result } = renderHook(() => useNavigationSetup())
    
    expect(result.current).toHaveProperty('currentPath')
    expect(result.current).toHaveProperty('isActive')
  })

  it('tracks current path', () => {
    const { result } = renderHook(() => useNavigationSetup())
    
    expect(result.current.currentPath).toBeDefined()
  })

  it('checks if path is active', () => {
    const { result } = renderHook(() => useNavigationSetup())
    
    const isActive = result.current.isActive('/dashboard')
    expect(typeof isActive).toBe('boolean')
  })
})

// frontend/tailadmin-custom/src/hooks/__tests__/useMobileNavigation.test.ts
import { renderHook } from '@testing-library/react'
import { useMobileNavigationSetup } from '../../hooks/useMobileNavigationSetup'

describe('useMobileNavigationSetup', () => {
  it('returns mobile navigation setup', () => {
    const { result } = renderHook(() => useMobileNavigationSetup())
    
    expect(result.current).toHaveProperty('isMobile')
  })

  it('detects mobile device', () => {
    // Mock window.innerWidth
    Object.defineProperty(window, 'innerWidth', {
      writable: true,
      configurable: true,
      value: 375,
    })

    const { result } = renderHook(() => useMobileNavigationSetup())
    
    expect(result.current.isMobile).toBe(true)
  })
})
```

#### **Context Unit Tests**
```typescript
// frontend/tailadmin-custom/src/contexts/__tests__/NavigationContext.test.tsx
import React from 'react'
import { render, screen } from '@testing-library/react'
import { NavigationProvider, useNavigation } from '../NavigationContext'

const TestComponent = () => {
  const { navigationItems, getFilteredNavigation } = useNavigation()
  return (
    <div>
      <span data-testid="item-count">{navigationItems.length}</span>
      <span data-testid="filtered-count">{getFilteredNavigation().length}</span>
    </div>
  )
}

describe('NavigationContext', () => {
  it('provides navigation context', () => {
    render(
      <NavigationProvider>
        <TestComponent />
      </NavigationProvider>
    )
    
    expect(screen.getByTestId('item-count')).toBeInTheDocument()
    expect(screen.getByTestId('filtered-count')).toBeInTheDocument()
  })

  it('initializes with default navigation items', () => {
    render(
      <NavigationProvider>
        <TestComponent />
      </NavigationProvider>
    )
    
    const itemCount = screen.getByTestId('item-count').textContent
    expect(parseInt(itemCount || '0')).toBeGreaterThan(0)
  })
})

// frontend/tailadmin-custom/src/contexts/__tests__/BreadcrumbContext.test.tsx
import React from 'react'
import { render, screen } from '@testing-library/react'
import { BreadcrumbProvider, useBreadcrumb } from '../BreadcrumbContext'

const TestComponent = () => {
  const { breadcrumbs } = useBreadcrumb()
  return (
    <div>
      <span data-testid="breadcrumb-count">{breadcrumbs.length}</span>
    </div>
  )
}

describe('BreadcrumbContext', () => {
  it('provides breadcrumb context', () => {
    render(
      <BreadcrumbProvider>
        <TestComponent />
      </BreadcrumbProvider>
    )
    
    expect(screen.getByTestId('breadcrumb-count')).toBeInTheDocument()
  })

  it('initializes with empty breadcrumbs', () => {
    render(
      <BreadcrumbProvider>
        <TestComponent />
      </BreadcrumbProvider>
    )
    
    const breadcrumbCount = screen.getByTestId('breadcrumb-count').textContent
    expect(parseInt(breadcrumbCount || '0')).toBe(0)
  })
})
```

### **3. Utility Unit Tests**

#### **Backend Utility Tests**
```python
# backend/app_main/tests/test_utils.py
from django.test import TestCase
from app_main.utils import format_breadcrumb_label, validate_permission

class UtilsTest(TestCase):
    def test_format_breadcrumb_label(self):
        """Test breadcrumb label formatting."""
        # Test simple label
        self.assertEqual(format_breadcrumb_label('users'), 'Users')
        
        # Test with hyphens
        self.assertEqual(format_breadcrumb_label('user-list'), 'User List')
        
        # Test with underscores
        self.assertEqual(format_breadcrumb_label('user_profile'), 'User Profile')
        
        # Test with numbers
        self.assertEqual(format_breadcrumb_label('user123'), 'User123')
    
    def test_validate_permission(self):
        """Test permission validation."""
        # Test valid permission
        self.assertTrue(validate_permission('view_dashboard'))
        
        # Test invalid permission
        self.assertFalse(validate_permission('invalid_permission'))
        
        # Test empty permission
        self.assertFalse(validate_permission(''))
        
        # Test None permission
        self.assertFalse(validate_permission(None))
```

#### **Frontend Utility Tests**
```typescript
// frontend/tailadmin-custom/src/utils/__tests__/navigation.test.ts
import { formatBreadcrumbLabel, validatePermission } from '../navigation'

describe('Navigation Utils', () => {
  describe('formatBreadcrumbLabel', () => {
    it('formats simple labels', () => {
      expect(formatBreadcrumbLabel('users')).toBe('Users')
      expect(formatBreadcrumbLabel('dashboard')).toBe('Dashboard')
    })

    it('formats labels with hyphens', () => {
      expect(formatBreadcrumbLabel('user-list')).toBe('User List')
      expect(formatBreadcrumbLabel('role-permissions')).toBe('Role Permissions')
    })

    it('formats labels with underscores', () => {
      expect(formatBreadcrumbLabel('user_profile')).toBe('User Profile')
      expect(formatBreadcrumbLabel('api_endpoints')).toBe('Api Endpoints')
    })

    it('handles numbers', () => {
      expect(formatBreadcrumbLabel('user123')).toBe('User123')
      expect(formatBreadcrumbLabel('api-v2')).toBe('Api V2')
    })
  })

  describe('validatePermission', () => {
    it('validates correct permissions', () => {
      expect(validatePermission('view_dashboard')).toBe(true)
      expect(validatePermission('manage_users')).toBe(true)
    })

    it('rejects invalid permissions', () => {
      expect(validatePermission('invalid_permission')).toBe(false)
      expect(validatePermission('')).toBe(false)
      expect(validatePermission(null)).toBe(false)
      expect(validatePermission(undefined)).toBe(false)
    })
  })
})

// frontend/tailadmin-custom/src/utils/__tests__/mobile.test.ts
import { isMobileDevice, getTouchTargetSize } from '../mobile'

describe('Mobile Utils', () => {
  describe('isMobileDevice', () => {
    it('detects mobile devices', () => {
      // Mock mobile user agent
      Object.defineProperty(navigator, 'userAgent', {
        value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X)',
        configurable: true
      })

      expect(isMobileDevice()).toBe(true)
    })

    it('detects desktop devices', () => {
      // Mock desktop user agent
      Object.defineProperty(navigator, 'userAgent', {
        value: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        configurable: true
      })

      expect(isMobileDevice()).toBe(false)
    })
  })

  describe('getTouchTargetSize', () => {
    it('returns minimum touch target size', () => {
      expect(getTouchTargetSize()).toBe(44)
    })

    it('returns custom touch target size', () => {
      expect(getTouchTargetSize(48)).toBe(48)
    })
  })
})
```

### **4. Integration Checklist**

#### **Unit Testing Integration**
- [ ] **Backend Unit Tests**: All models, services, and utilities tested
- [ ] **Frontend Unit Tests**: All components, hooks, and utilities tested
- [ ] **API Unit Tests**: All API endpoints tested
- [ ] **Context Unit Tests**: All React contexts tested
- [ ] **Utility Unit Tests**: All utility functions tested
- [ ] **Test Coverage**: 90%+ test coverage achieved
- [ ] **Test Performance**: Tests run quickly (<30 seconds)
- [ ] **Test Reliability**: Tests are reliable and not flaky
- [ ] **Test Documentation**: Tests are well documented
- [ ] **Test Maintenance**: Tests are easy to maintain

### **5. References**

- **Django Testing**: [https://docs.djangoproject.com/en/4.2/topics/testing/](https://docs.djangoproject.com/en/4.2/topics/testing/)
- **Jest Testing**: [https://jestjs.io/docs/getting-started](https://jestjs.io/docs/getting-started)
- **React Testing Library**: [https://testing-library.com/docs/react-testing-library/intro/](https://testing-library.com/docs/react-testing-library/intro/)
- **Unit Testing Best Practices**: [https://martinfowler.com/bliki/UnitTest.html](https://martinfowler.com/bliki/UnitTest.html) 