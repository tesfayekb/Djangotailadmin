# Mobile Navigation Implementation
## Phase 6: Responsive Mobile Navigation System

### Overview

This document provides the complete implementation for the mobile navigation system that handles responsive navigation patterns and mobile-specific navigation components for the multi-tenant SaaS application.

### **1. Mobile Navigation Context**

#### **Mobile Navigation State Management**
```typescript
// frontend/tailadmin-custom/src/contexts/MobileNavigationContext.tsx
import React, { createContext, useContext, useState, useEffect } from 'react';
import { useRouter } from 'next/router';

interface MobileNavigationState {
  isOpen: boolean;
  isAnimating: boolean;
  currentSection: string | null;
}

interface MobileNavigationContextType {
  state: MobileNavigationState;
  openMobileMenu: () => void;
  closeMobileMenu: () => void;
  toggleMobileMenu: () => void;
  setCurrentSection: (section: string | null) => void;
  isMobile: boolean;
}

const MobileNavigationContext = createContext<MobileNavigationContextType | undefined>(undefined);

export const MobileNavigationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [state, setState] = useState<MobileNavigationState>({
    isOpen: false,
    isAnimating: false,
    currentSection: null
  });
  const [isMobile, setIsMobile] = useState(false);
  const router = useRouter();

  // Check if device is mobile
  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 1024); // lg breakpoint
    };

    checkMobile();
    window.addEventListener('resize', checkMobile);

    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  // Close mobile menu on route change
  useEffect(() => {
    if (state.isOpen) {
      closeMobileMenu();
    }
  }, [router.asPath]);

  const openMobileMenu = () => {
    setState(prev => ({
      ...prev,
      isOpen: true,
      isAnimating: true
    }));

    // Prevent body scroll
    document.body.style.overflow = 'hidden';

    // End animation after transition
    setTimeout(() => {
      setState(prev => ({
        ...prev,
        isAnimating: false
      }));
    }, 300);
  };

  const closeMobileMenu = () => {
    setState(prev => ({
      ...prev,
      isAnimating: true
    }));

    // Allow body scroll
    document.body.style.overflow = '';

    // Close after animation
    setTimeout(() => {
      setState(prev => ({
        ...prev,
        isOpen: false,
        isAnimating: false
      }));
    }, 300);
  };

  const toggleMobileMenu = () => {
    if (state.isOpen) {
      closeMobileMenu();
    } else {
      openMobileMenu();
    }
  };

  const setCurrentSection = (section: string | null) => {
    setState(prev => ({
      ...prev,
      currentSection: section
    }));
  };

  return (
    <MobileNavigationContext.Provider value={{
      state,
      openMobileMenu,
      closeMobileMenu,
      toggleMobileMenu,
      setCurrentSection,
      isMobile
    }}>
      {children}
    </MobileNavigationContext.Provider>
  );
};

export const useMobileNavigation = () => {
  const context = useContext(MobileNavigationContext);
  if (!context) {
    throw new Error('useMobileNavigation must be used within MobileNavigationProvider');
  }
  return context;
};
```

### **2. Mobile Navigation Components**

#### **Mobile Navigation Menu**
```typescript
// frontend/tailadmin-custom/src/components/navigation/MobileNavigationMenu.tsx
import React, { useState } from 'react';
import Link from 'next/link';
import { 
  XMarkIcon, 
  ChevronDownIcon,
  ChevronRightIcon,
  HomeIcon,
  UsersIcon,
  CogIcon,
  ShieldIcon,
  CreditCardIcon,
  ListIcon,
  UserIcon,
  BellIcon,
  Cog6ToothIcon
} from '@heroicons/react/24/outline';
import { useNavigation } from '../../contexts/NavigationContext';
import { useMobileNavigation } from '../../contexts/MobileNavigationContext';
import { useTenant } from '../../contexts/TenantContext';

interface MobileNavigationItemProps {
  item: any;
  level?: number;
  onItemClick?: () => void;
}

const MobileNavigationItem: React.FC<MobileNavigationItemProps> = ({ 
  item, 
  level = 0, 
  onItemClick 
}) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const router = useRouter();
  const isActive = router.asPath.startsWith(item.path);

  const handleClick = () => {
    if (item.children && item.children.length > 0) {
      setIsExpanded(!isExpanded);
    } else {
      onItemClick?.();
    }
  };

  const iconMap: Record<string, React.ComponentType<any>> = {
    HomeIcon,
    UsersIcon,
    CogIcon,
    ShieldIcon,
    CreditCardIcon,
    ListIcon,
    UserIcon,
    BellIcon,
    Cog6ToothIcon
  };

  const IconComponent = iconMap[item.icon] || HomeIcon;

  return (
    <div className={`ml-${level * 4}`}>
      <button
        onClick={handleClick}
        className={`w-full flex items-center justify-between px-4 py-3 text-sm font-medium rounded-md transition-colors ${
          isActive
            ? 'bg-blue-100 text-blue-700'
            : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
        }`}
      >
        <div className="flex items-center">
          <IconComponent className="mr-3 h-5 w-5" />
          <span>{item.label}</span>
          {item.badge && (
            <span className={`ml-2 inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-${item.badge.color}-100 text-${item.badge.color}-800`}>
              {item.badge.text}
            </span>
          )}
        </div>
        {item.children && item.children.length > 0 && (
          <ChevronDownIcon 
            className={`h-4 w-4 transition-transform ${isExpanded ? 'rotate-180' : ''}`} 
          />
        )}
      </button>
      
      {item.children && item.children.length > 0 && isExpanded && (
        <div className="mt-1 space-y-1">
          {item.children.map((child: any) => (
            <MobileNavigationItem
              key={child.id}
              item={child}
              level={level + 1}
              onItemClick={onItemClick}
            />
          ))}
        </div>
      )}
    </div>
  );
};

export const MobileNavigationMenu: React.FC = () => {
  const { getFilteredNavigation } = useNavigation();
  const { closeMobileMenu } = useMobileNavigation();
  const { currentTenant } = useTenant();
  const navigationItems = getFilteredNavigation();

  const handleItemClick = () => {
    closeMobileMenu();
  };

  return (
    <div className="flex-1 h-0 pt-5 pb-4 overflow-y-auto">
      <div className="flex-shrink-0 flex items-center px-4 mb-6">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-sm">
                {currentTenant?.name?.charAt(0) || 'T'}
              </span>
            </div>
          </div>
          <div className="ml-3">
            <h1 className="text-lg font-semibold text-gray-900">
              {currentTenant?.name || 'Dashboard'}
            </h1>
            <p className="text-sm text-gray-500">
              {currentTenant?.domain || 'tenant.example.com'}
            </p>
          </div>
        </div>
      </div>
      
      <nav className="px-2 space-y-1">
        {navigationItems.map((item) => (
          <MobileNavigationItem
            key={item.id}
            item={item}
            onItemClick={handleItemClick}
          />
        ))}
      </nav>
    </div>
  );
};
```

### **3. Mobile Navigation Overlay**

#### **Mobile Navigation Overlay Component**
```typescript
// frontend/tailadmin-custom/src/components/navigation/MobileNavigationOverlay.tsx
import React from 'react';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { MobileNavigationMenu } from './MobileNavigationMenu';
import { useMobileNavigation } from '../../contexts/MobileNavigationContext';

export const MobileNavigationOverlay: React.FC = () => {
  const { state, closeMobileMenu } = useMobileNavigation();

  if (!state.isOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 lg:hidden">
      {/* Backdrop */}
      <div 
        className="fixed inset-0 bg-gray-600 bg-opacity-75 transition-opacity"
        onClick={closeMobileMenu}
      />
      
      {/* Mobile menu */}
      <div className="relative flex-1 flex flex-col max-w-xs w-full bg-white">
        <div className="absolute top-0 right-0 -mr-12 pt-2">
          <button
            type="button"
            className="ml-1 flex items-center justify-center h-10 w-10 rounded-full focus:outline-none focus:ring-2 focus:ring-inset focus:ring-white"
            onClick={closeMobileMenu}
          >
            <span className="sr-only">Close sidebar</span>
            <XMarkIcon className="h-6 w-6 text-white" />
          </button>
        </div>
        
        <MobileNavigationMenu />
        
        {/* Mobile menu footer */}
        <div className="flex-shrink-0 flex border-t border-gray-200 p-4">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-gray-300 rounded-full flex items-center justify-center">
                <UserIcon className="h-5 w-5 text-gray-600" />
              </div>
            </div>
            <div className="ml-3">
              <p className="text-sm font-medium text-gray-700">
                User Name
              </p>
              <p className="text-xs text-gray-500">
                user@example.com
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
```

### **4. Mobile Navigation Toggle**

#### **Mobile Navigation Toggle Button**
```typescript
// frontend/tailadmin-custom/src/components/navigation/MobileNavigationToggle.tsx
import React from 'react';
import { Bars3Icon } from '@heroicons/react/24/outline';
import { useMobileNavigation } from '../../contexts/MobileNavigationContext';

interface MobileNavigationToggleProps {
  className?: string;
}

export const MobileNavigationToggle: React.FC<MobileNavigationToggleProps> = ({ 
  className = '' 
}) => {
  const { toggleMobileMenu, isMobile } = useMobileNavigation();

  if (!isMobile) {
    return null;
  }

  return (
    <button
      type="button"
      className={`inline-flex items-center justify-center p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-inset focus:ring-blue-500 ${className}`}
      onClick={toggleMobileMenu}
    >
      <span className="sr-only">Open main menu</span>
      <Bars3Icon className="block h-6 w-6" />
    </button>
  );
};
```

### **5. Mobile Navigation Hook**

#### **Custom Mobile Navigation Hook**
```typescript
// frontend/tailadmin-custom/src/hooks/useMobileNavigationSetup.ts
import { useEffect } from 'react';
import { useRouter } from 'next/router';
import { useMobileNavigation } from '../contexts/MobileNavigationContext';

export const useMobileNavigationSetup = () => {
  const router = useRouter();
  const { closeMobileMenu, isMobile } = useMobileNavigation();

  // Close mobile menu on route change
  useEffect(() => {
    closeMobileMenu();
  }, [router.asPath, closeMobileMenu]);

  // Handle escape key
  useEffect(() => {
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        closeMobileMenu();
      }
    };

    if (isMobile) {
      document.addEventListener('keydown', handleEscape);
    }

    return () => {
      document.removeEventListener('keydown', handleEscape);
    };
  }, [isMobile, closeMobileMenu]);

  return {
    isMobile
  };
};
```

### **6. Mobile Navigation Service**

#### **Backend Mobile Navigation Service**
```python
# backend/app_main/services/mobile_navigation_service.py
from typing import List, Dict, Any
from django.contrib.auth.models import Permission
from tenants.permissions import TenantPermission

class MobileNavigationService:
    """Service for managing mobile navigation."""
    
    def __init__(self, user, tenant=None):
        self.user = user
        self.tenant = tenant or getattr(user, 'current_tenant', None)
    
    def get_mobile_navigation_items(self) -> List[Dict[str, Any]]:
        """Get navigation items optimized for mobile."""
        all_permissions = self.get_user_permissions()
        
        mobile_navigation_items = [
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
        
        return self._filter_navigation_by_permissions(mobile_navigation_items, all_permissions)
    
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

### **7. Mobile Navigation API Views**

#### **Mobile Navigation API Endpoints**
```python
# backend/app_main/views/mobile_navigation_views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from app_main.services.mobile_navigation_service import MobileNavigationService

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_mobile_navigation_items(request):
    """Get mobile navigation items for the current user."""
    try:
        mobile_navigation_service = MobileNavigationService(request.user)
        navigation_items = mobile_navigation_service.get_mobile_navigation_items()
        
        return Response({
            'success': True,
            'data': navigation_items
        })
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
```

### **8. Mobile Navigation URLs**

#### **Mobile Navigation URL Configuration**
```python
# backend/app_main/urls.py
from django.urls import path
from .views.mobile_navigation_views import get_mobile_navigation_items

urlpatterns = [
    # ... other URLs ...
    path('api/mobile-navigation/items/', get_mobile_navigation_items, name='mobile-navigation-items'),
]
```

### **9. Mobile Navigation Tests**

#### **Mobile Navigation Service Tests**
```python
# backend/app_main/tests/test_mobile_navigation_service.py
import pytest
from django.test import TestCase
from django.contrib.auth.models import User
from tenants.models import Client, TenantUser
from app_main.services.mobile_navigation_service import MobileNavigationService

class MobileNavigationServiceTest(TestCase):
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
    
    def test_get_mobile_navigation_items(self):
        """Test getting mobile navigation items."""
        service = MobileNavigationService(self.user, self.tenant)
        items = service.get_mobile_navigation_items()
        
        # Should return list of navigation items
        self.assertIsInstance(items, list)
        
        # Should have required structure
        for item in items:
            self.assertIn('id', item)
            self.assertIn('label', item)
            self.assertIn('path', item)
            self.assertIn('icon', item)
    
    def test_mobile_navigation_permissions(self):
        """Test mobile navigation respects permissions."""
        service = MobileNavigationService(self.user, self.tenant)
        
        # Test with no permissions
        items = service.get_mobile_navigation_items()
        # Should only show items without permission requirements
        for item in items:
            if item.get('permission'):
                self.assertFalse(True, f"Item {item['id']} should not be shown without permission")
```

### **10. Mobile Navigation Integration**

#### **Integration with Layout**
```typescript
// frontend/tailadmin-custom/src/components/layout/MobileLayout.tsx
import React from 'react';
import { MobileNavigationToggle } from '../navigation/MobileNavigationToggle';
import { MobileNavigationOverlay } from '../navigation/MobileNavigationOverlay';
import { useMobileNavigation } from '../../contexts/MobileNavigationContext';

interface MobileLayoutProps {
  children: React.ReactNode;
}

export const MobileLayout: React.FC<MobileLayoutProps> = ({ children }) => {
  const { isMobile } = useMobileNavigation();

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Mobile Header */}
      {isMobile && (
        <header className="bg-white shadow lg:hidden">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between items-center py-4">
              <div className="flex items-center">
                <h1 className="text-xl font-semibold text-gray-900">
                  Dashboard
                </h1>
              </div>
              <MobileNavigationToggle />
            </div>
          </div>
        </header>
      )}

      {/* Mobile Navigation Overlay */}
      <MobileNavigationOverlay />

      {/* Main Content */}
      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        {children}
      </main>
    </div>
  );
};
```

### **11. Mobile Navigation Styling**

#### **Mobile Navigation CSS**
```css
/* Mobile navigation styles */
.mobile-navigation-overlay {
  @apply fixed inset-0 z-50 lg:hidden;
}

.mobile-navigation-backdrop {
  @apply fixed inset-0 bg-gray-600 bg-opacity-75 transition-opacity;
}

.mobile-navigation-menu {
  @apply relative flex-1 flex flex-col max-w-xs w-full bg-white;
}

.mobile-navigation-item {
  @apply w-full flex items-center justify-between px-4 py-3 text-sm font-medium rounded-md transition-colors;
}

.mobile-navigation-item.active {
  @apply bg-blue-100 text-blue-700;
}

.mobile-navigation-item:not(.active) {
  @apply text-gray-600 hover:bg-gray-50 hover:text-gray-900;
}

.mobile-navigation-toggle {
  @apply inline-flex items-center justify-center p-2 rounded-md text-gray-400 hover:text-gray-500 hover:bg-gray-100;
}
```

### **12. Integration Checklist**

#### **Mobile Navigation System Integration**
- [ ] **Mobile Navigation Context**: Implemented with state management
- [ ] **Mobile Navigation Menu**: Component with responsive design
- [ ] **Mobile Navigation Overlay**: Full-screen mobile menu
- [ ] **Mobile Navigation Toggle**: Toggle button for mobile menu
- [ ] **Mobile Navigation Hook**: Custom hook for mobile navigation
- [ ] **Mobile Navigation Service**: Backend service for mobile navigation
- [ ] **Mobile Navigation API**: REST endpoints for mobile navigation
- [ ] **Mobile Navigation Tests**: Comprehensive test coverage
- [ ] **Responsive Design**: Mobile-first responsive design
- [ ] **Touch Interactions**: Optimized for touch devices
- [ ] **Accessibility**: Mobile navigation accessibility features
- [ ] **Performance**: Optimized mobile navigation performance

### **13. References**

- **React Context API**: [https://react.dev/reference/react/createContext](https://react.dev/reference/react/createContext)
- **Tailwind CSS Responsive Design**: [https://tailwindcss.com/docs/responsive-design](https://tailwindcss.com/docs/responsive-design)
- **Mobile-First Design**: [https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Responsive/Mobile_first](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Responsive/Mobile_first)
- **Touch Interactions**: [https://developer.mozilla.org/en-US/docs/Web/API/Touch_events](https://developer.mozilla.org/en-US/docs/Web/API/Touch_events) 