# Navigation Context Implementation
## Phase 6: Dynamic Navigation with Permission-Based Filtering

### Overview

This document provides the complete implementation for the navigation context system that handles dynamic navigation with permission-based filtering for the multi-tenant SaaS application.

### **1. Navigation Context Implementation**

#### **Navigation Context Setup**
```typescript
// frontend/tailadmin-custom/src/contexts/NavigationContext.tsx
import React, { createContext, useContext, useState, useEffect } from 'react';
import { usePermissions } from './PermissionContext';
import { useTenant } from './TenantContext';

interface NavigationItem {
  id: string;
  label: string;
  path: string;
  icon: string;
  permission?: string;
  children?: NavigationItem[];
  badge?: {
    text: string;
    color: 'primary' | 'secondary' | 'success' | 'warning' | 'danger';
  };
  external?: boolean;
}

interface NavigationContextType {
  navigationItems: NavigationItem[];
  setNavigationItems: (items: NavigationItem[]) => void;
  getFilteredNavigation: () => NavigationItem[];
  activeItem: string | null;
  setActiveItem: (itemId: string | null) => void;
  breadcrumbs: NavigationItem[];
  updateBreadcrumbs: (path: string) => void;
}

const NavigationContext = createContext<NavigationContextType | undefined>(undefined);

export const NavigationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [navigationItems, setNavigationItems] = useState<NavigationItem[]>([]);
  const [activeItem, setActiveItem] = useState<string | null>(null);
  const [breadcrumbs, setBreadcrumbs] = useState<NavigationItem[]>([]);
  const { hasPermission } = usePermissions();
  const { currentTenant } = useTenant();

  // Filter navigation items based on permissions
  const getFilteredNavigation = () => {
    const filterItems = (items: NavigationItem[]): NavigationItem[] => {
      return items.filter(item => {
        // Check permission if specified
        if (item.permission && !hasPermission(item.permission)) {
          return false;
        }

        // Filter children recursively
        if (item.children) {
          item.children = filterItems(item.children);
          // Remove parent if no children remain
          if (item.children.length === 0) {
            return false;
          }
        }

        return true;
      });
    };

    return filterItems(navigationItems);
  };

  // Update breadcrumbs based on current path
  const updateBreadcrumbs = (path: string) => {
    const pathSegments = path.split('/').filter(Boolean);
    const breadcrumbItems: NavigationItem[] = [];
    
    let currentPath = '';
    pathSegments.forEach((segment, index) => {
      currentPath += `/${segment}`;
      
      // Find navigation item for this path
      const findItem = (items: NavigationItem[]): NavigationItem | null => {
        for (const item of items) {
          if (item.path === currentPath) {
            return item;
          }
          if (item.children) {
            const found = findItem(item.children);
            if (found) return found;
          }
        }
        return null;
      };

      const item = findItem(navigationItems);
      if (item) {
        breadcrumbItems.push({
          ...item,
          active: index === pathSegments.length - 1
        });
      }
    });

    setBreadcrumbs(breadcrumbItems);
  };

  // Initialize default navigation items
  useEffect(() => {
    const defaultNavigation: NavigationItem[] = [
      {
        id: 'dashboard',
        label: 'Dashboard',
        path: '/dashboard',
        icon: 'HomeIcon',
        permission: 'view_dashboard'
      },
      {
        id: 'users',
        label: 'Users',
        path: '/users',
        icon: 'UsersIcon',
        permission: 'view_users',
        children: [
          {
            id: 'users-list',
            label: 'User List',
            path: '/users/list',
            icon: 'ListIcon',
            permission: 'view_users'
          },
          {
            id: 'users-roles',
            label: 'Roles & Permissions',
            path: '/users/roles',
            icon: 'ShieldIcon',
            permission: 'manage_roles'
          }
        ]
      },
      {
        id: 'settings',
        label: 'Settings',
        path: '/settings',
        icon: 'CogIcon',
        permission: 'view_settings',
        children: [
          {
            id: 'settings-general',
            label: 'General',
            path: '/settings/general',
            icon: 'CogIcon',
            permission: 'view_settings'
          },
          {
            id: 'settings-security',
            label: 'Security',
            path: '/settings/security',
            icon: 'ShieldIcon',
            permission: 'manage_security'
          },
          {
            id: 'settings-billing',
            label: 'Billing',
            path: '/settings/billing',
            icon: 'CreditCardIcon',
            permission: 'view_billing'
          }
        ]
      }
    ];

    setNavigationItems(defaultNavigation);
  }, []);

  return (
    <NavigationContext.Provider value={{
      navigationItems,
      setNavigationItems,
      getFilteredNavigation,
      activeItem,
      setActiveItem,
      breadcrumbs,
      updateBreadcrumbs
    }}>
      {children}
    </NavigationContext.Provider>
  );
};

export const useNavigation = () => {
  const context = useContext(NavigationContext);
  if (!context) {
    throw new Error('useNavigation must be used within NavigationProvider');
  }
  return context;
};
```

### **2. Navigation Hook Implementation**

#### **Custom Navigation Hook**
```typescript
// frontend/tailadmin-custom/src/hooks/useNavigation.ts
import { useRouter } from 'next/router';
import { useEffect } from 'react';
import { useNavigation } from '../contexts/NavigationContext';

export const useNavigationSetup = () => {
  const router = useRouter();
  const { setActiveItem, updateBreadcrumbs } = useNavigation();

  useEffect(() => {
    // Update active item based on current route
    const currentPath = router.asPath;
    const pathSegments = currentPath.split('/').filter(Boolean);
    
    if (pathSegments.length > 0) {
      setActiveItem(pathSegments[0]);
    }

    // Update breadcrumbs
    updateBreadcrumbs(currentPath);
  }, [router.asPath, setActiveItem, updateBreadcrumbs]);

  return {
    currentPath: router.asPath,
    isActive: (path: string) => router.asPath.startsWith(path)
  };
};
```

### **3. Navigation Components**

#### **Main Navigation Component**
```typescript
// frontend/tailadmin-custom/src/components/navigation/MainNavigation.tsx
import React from 'react';
import Link from 'next/link';
import { useNavigation } from '../../contexts/NavigationContext';
import { useNavigationSetup } from '../../hooks/useNavigation';
import { 
  HomeIcon, 
  UsersIcon, 
  CogIcon, 
  ShieldIcon, 
  CreditCardIcon,
  ListIcon,
  ChevronDownIcon 
} from '@heroicons/react/24/outline';

const iconMap: Record<string, React.ComponentType<any>> = {
  HomeIcon,
  UsersIcon,
  CogIcon,
  ShieldIcon,
  CreditCardIcon,
  ListIcon,
  ChevronDownIcon
};

interface NavigationItemProps {
  item: any;
  isActive: boolean;
  level?: number;
}

const NavigationItem: React.FC<NavigationItemProps> = ({ item, isActive, level = 0 }) => {
  const [isExpanded, setIsExpanded] = React.useState(false);
  const IconComponent = iconMap[item.icon] || HomeIcon;

  const handleClick = () => {
    if (item.children && item.children.length > 0) {
      setIsExpanded(!isExpanded);
    }
  };

  return (
    <div className={`ml-${level * 4}`}>
      <Link
        href={item.path}
        className={`flex items-center px-4 py-2 text-sm font-medium rounded-md transition-colors ${
          isActive
            ? 'bg-blue-100 text-blue-700 border-r-2 border-blue-500'
            : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
        }`}
        onClick={handleClick}
      >
        <IconComponent className="mr-3 h-5 w-5" />
        <span className="flex-1">{item.label}</span>
        {item.badge && (
          <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-${item.badge.color}-100 text-${item.badge.color}-800`}>
            {item.badge.text}
          </span>
        )}
        {item.children && item.children.length > 0 && (
          <ChevronDownIcon 
            className={`ml-auto h-4 w-4 transition-transform ${isExpanded ? 'rotate-180' : ''}`} 
          />
        )}
      </Link>
      
      {item.children && item.children.length > 0 && isExpanded && (
        <div className="mt-1">
          {item.children.map((child: any) => (
            <NavigationItem
              key={child.id}
              item={child}
              isActive={false}
              level={level + 1}
            />
          ))}
        </div>
      )}
    </div>
  );
};

export const MainNavigation: React.FC = () => {
  const { getFilteredNavigation } = useNavigation();
  const { isActive } = useNavigationSetup();
  const navigationItems = getFilteredNavigation();

  return (
    <nav className="space-y-1">
      {navigationItems.map((item) => (
        <NavigationItem
          key={item.id}
          item={item}
          isActive={isActive(item.path)}
        />
      ))}
    </nav>
  );
};
```

### **4. Breadcrumb Component**

#### **Breadcrumb Implementation**
```typescript
// frontend/tailadmin-custom/src/components/navigation/Breadcrumb.tsx
import React from 'react';
import Link from 'next/link';
import { ChevronRightIcon, HomeIcon } from '@heroicons/react/24/outline';
import { useNavigation } from '../../contexts/NavigationContext';

export const Breadcrumb: React.FC = () => {
  const { breadcrumbs } = useNavigation();

  if (breadcrumbs.length === 0) {
    return null;
  }

  return (
    <nav className="flex" aria-label="Breadcrumb">
      <ol className="flex items-center space-x-2">
        <li>
          <Link
            href="/dashboard"
            className="text-gray-400 hover:text-gray-500"
          >
            <HomeIcon className="h-5 w-5" />
            <span className="sr-only">Home</span>
          </Link>
        </li>
        
        {breadcrumbs.map((item, index) => (
          <li key={item.id} className="flex items-center">
            <ChevronRightIcon className="h-4 w-4 text-gray-400" />
            <Link
              href={item.path}
              className={`ml-2 text-sm font-medium ${
                item.active
                  ? 'text-gray-900'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              {item.label}
            </Link>
          </li>
        ))}
      </ol>
    </nav>
  );
};
```

### **5. Mobile Navigation**

#### **Mobile Navigation Component**
```typescript
// frontend/tailadmin-custom/src/components/navigation/MobileNavigation.tsx
import React, { useState } from 'react';
import { Bars3Icon, XMarkIcon } from '@heroicons/react/24/outline';
import { MainNavigation } from './MainNavigation';
import { useTenant } from '../../contexts/TenantContext';

export const MobileNavigation: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const { currentTenant } = useTenant();

  return (
    <div className="lg:hidden">
      {/* Mobile menu button */}
      <button
        type="button"
        className="inline-flex items-center justify-center p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100"
        onClick={() => setIsOpen(!isOpen)}
      >
        <span className="sr-only">Open main menu</span>
        {isOpen ? (
          <XMarkIcon className="block h-6 w-6" />
        ) : (
          <Bars3Icon className="block h-6 w-6" />
        )}
      </button>

      {/* Mobile menu */}
      {isOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="fixed inset-0 bg-gray-600 bg-opacity-75" onClick={() => setIsOpen(false)} />
          
          <div className="relative flex-1 flex flex-col max-w-xs w-full bg-white">
            <div className="absolute top-0 right-0 -mr-12 pt-2">
              <button
                type="button"
                className="ml-1 flex items-center justify-center h-10 w-10 rounded-full focus:outline-none focus:ring-2 focus:ring-inset focus:ring-white"
                onClick={() => setIsOpen(false)}
              >
                <span className="sr-only">Close sidebar</span>
                <XMarkIcon className="h-6 w-6 text-white" />
              </button>
            </div>
            
            <div className="flex-1 h-0 pt-5 pb-4 overflow-y-auto">
              <div className="flex-shrink-0 flex items-center px-4">
                <h1 className="text-lg font-semibold text-gray-900">
                  {currentTenant?.name || 'Dashboard'}
                </h1>
              </div>
              <nav className="mt-5 px-2 space-y-1">
                <MainNavigation />
              </nav>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
```

### **6. Navigation Service**

#### **Backend Navigation API**
```python
# backend/app_main/services/navigation_service.py
from typing import List, Dict, Any
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from tenants.models import TenantUser, TenantRole
from tenants.permissions import TenantPermission

class NavigationService:
    """Service for managing navigation items and permissions."""
    
    def __init__(self, user, tenant=None):
        self.user = user
        self.tenant = tenant or getattr(user, 'current_tenant', None)
    
    def get_user_permissions(self) -> List[str]:
        """Get all permissions for the current user in the current tenant."""
        if not self.user or not self.tenant:
            return []
        
        permissions = []
        
        # Get user's direct permissions
        user_permissions = TenantPermission.objects.filter(
            user=self.user,
            tenant=self.tenant
        ).values_list('permission__codename', flat=True)
        permissions.extend(user_permissions)
        
        # Get permissions from user's roles
        user_roles = TenantUserRole.objects.filter(
            user=self.user,
            tenant=self.tenant
        ).prefetch_related('role__permissions')
        
        for user_role in user_roles:
            role_permissions = user_role.role.permissions.values_list(
                'permission__codename', flat=True
            )
            permissions.extend(role_permissions)
        
        return list(set(permissions))
    
    def get_navigation_items(self) -> List[Dict[str, Any]]:
        """Get navigation items filtered by user permissions."""
        all_permissions = self.get_user_permissions()
        
        navigation_items = [
            {
                'id': 'dashboard',
                'label': 'Dashboard',
                'path': '/dashboard',
                'icon': 'HomeIcon',
                'permission': 'view_dashboard',
                'children': []
            },
            {
                'id': 'users',
                'label': 'Users',
                'path': '/users',
                'icon': 'UsersIcon',
                'permission': 'view_users',
                'children': [
                    {
                        'id': 'users-list',
                        'label': 'User List',
                        'path': '/users/list',
                        'icon': 'ListIcon',
                        'permission': 'view_users'
                    },
                    {
                        'id': 'users-roles',
                        'label': 'Roles & Permissions',
                        'path': '/users/roles',
                        'icon': 'ShieldIcon',
                        'permission': 'manage_roles'
                    }
                ]
            },
            {
                'id': 'settings',
                'label': 'Settings',
                'path': '/settings',
                'icon': 'CogIcon',
                'permission': 'view_settings',
                'children': [
                    {
                        'id': 'settings-general',
                        'label': 'General',
                        'path': '/settings/general',
                        'icon': 'CogIcon',
                        'permission': 'view_settings'
                    },
                    {
                        'id': 'settings-security',
                        'label': 'Security',
                        'path': '/settings/security',
                        'icon': 'ShieldIcon',
                        'permission': 'manage_security'
                    },
                    {
                        'id': 'settings-billing',
                        'label': 'Billing',
                        'path': '/settings/billing',
                        'icon': 'CreditCardIcon',
                        'permission': 'view_billing'
                    }
                ]
            }
        ]
        
        return self._filter_navigation_by_permissions(navigation_items, all_permissions)
    
    def _filter_navigation_by_permissions(self, items: List[Dict], permissions: List[str]) -> List[Dict]:
        """Recursively filter navigation items based on permissions."""
        filtered_items = []
        
        for item in items:
            # Check if user has permission for this item
            if item.get('permission') and item['permission'] not in permissions:
                continue
            
            # Filter children recursively
            if item.get('children'):
                filtered_children = self._filter_navigation_by_permissions(
                    item['children'], permissions
                )
                if filtered_children:
                    item['children'] = filtered_children
                else:
                    # Skip parent if no children remain
                    continue
            
            filtered_items.append(item)
        
        return filtered_items
```

### **7. Navigation API Views**

#### **Navigation API Endpoints**
```python
# backend/app_main/views/navigation_views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from app_main.services.navigation_service import NavigationService
from tenants.permissions import TenantPermission

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_navigation_items(request):
    """Get navigation items for the current user."""
    try:
        navigation_service = NavigationService(request.user)
        navigation_items = navigation_service.get_navigation_items()
        
        return Response({
            'success': True,
            'data': navigation_items
        })
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_permissions(request):
    """Get all permissions for the current user."""
    try:
        navigation_service = NavigationService(request.user)
        permissions = navigation_service.get_user_permissions()
        
        return Response({
            'success': True,
            'data': permissions
        })
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
```

### **8. Navigation URLs**

#### **Navigation URL Configuration**
```python
# backend/app_main/urls.py
from django.urls import path
from .views.navigation_views import get_navigation_items, get_user_permissions

urlpatterns = [
    # ... other URLs ...
    path('api/navigation/items/', get_navigation_items, name='navigation-items'),
    path('api/navigation/permissions/', get_user_permissions, name='user-permissions'),
]
```

### **9. Navigation Tests**

#### **Navigation Service Tests**
```python
# backend/app_main/tests/test_navigation_service.py
import pytest
from django.test import TestCase
from django.contrib.auth.models import User
from tenants.models import Client, TenantUser
from app_main.services.navigation_service import NavigationService

class NavigationServiceTest(TestCase):
    def setUp(self):
        # Create test tenant
        self.tenant = Client.objects.create(
            name='Test Company',
            schema_name='test_company',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create tenant user
        self.tenant_user = TenantUser.objects.create(
            user=self.user,
            tenant=self.tenant
        )
    
    def test_get_user_permissions(self):
        """Test getting user permissions."""
        service = NavigationService(self.user, self.tenant)
        permissions = service.get_user_permissions()
        
        # Should return list of permissions
        self.assertIsInstance(permissions, list)
    
    def test_get_navigation_items(self):
        """Test getting navigation items."""
        service = NavigationService(self.user, self.tenant)
        items = service.get_navigation_items()
        
        # Should return list of navigation items
        self.assertIsInstance(items, list)
        
        # Should have required structure
        for item in items:
            self.assertIn('id', item)
            self.assertIn('label', item)
            self.assertIn('path', item)
            self.assertIn('icon', item)
    
    def test_filter_navigation_by_permissions(self):
        """Test filtering navigation by permissions."""
        service = NavigationService(self.user, self.tenant)
        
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
        filtered = service._filter_navigation_by_permissions(test_items, [])
        self.assertEqual(len(filtered), 0)
        
        # Test with some permissions
        filtered = service._filter_navigation_by_permissions(
            test_items, ['view_test1']
        )
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]['id'], 'test1')
```

### **10. Integration Checklist**

#### **Navigation System Integration**
- [ ] **Navigation Context**: Implemented with permission filtering
- [ ] **Navigation Hook**: Created for route-based navigation
- [ ] **Main Navigation**: Component with permission-based rendering
- [ ] **Breadcrumb Component**: Implemented with dynamic updates
- [ ] **Mobile Navigation**: Responsive navigation for mobile devices
- [ ] **Navigation Service**: Backend service for navigation management
- [ ] **Navigation API**: REST endpoints for navigation data
- [ ] **Navigation Tests**: Comprehensive test coverage
- [ ] **Permission Integration**: Navigation filtered by user permissions
- [ ] **Tenant Integration**: Navigation adapted for multi-tenant setup

### **11. References**

- **TailAdmin Documentation**: [https://tailadmin.com/docs](https://tailadmin.com/docs)
- **React Context API**: [https://react.dev/reference/react/createContext](https://react.dev/reference/react/createContext)
- **Next.js Router**: [https://nextjs.org/docs/routing](https://nextjs.org/docs/routing)
- **Django Permissions**: [https://docs.djangoproject.com/en/4.2/topics/auth/default/](https://docs.djangoproject.com/en/4.2/topics/auth/default/) 