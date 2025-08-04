# Breadcrumb Navigation Implementation
## Phase 6: Dynamic Breadcrumb System with Navigation Tracking

### Overview

This document provides the complete implementation for the breadcrumb navigation system that provides dynamic breadcrumb generation and navigation tracking for the multi-tenant SaaS application.

### **1. Breadcrumb Context Implementation**

#### **Breadcrumb Context Setup**
```typescript
// frontend/tailadmin-custom/src/contexts/BreadcrumbContext.tsx
import React, { createContext, useContext, useState, useEffect } from 'react';
import { useRouter } from 'next/router';

interface BreadcrumbItem {
  id: string;
  label: string;
  path: string;
  icon?: string;
  active?: boolean;
  external?: boolean;
}

interface BreadcrumbContextType {
  breadcrumbs: BreadcrumbItem[];
  setBreadcrumbs: (items: BreadcrumbItem[]) => void;
  addBreadcrumb: (item: BreadcrumbItem) => void;
  removeBreadcrumb: (id: string) => void;
  clearBreadcrumbs: () => void;
  updateBreadcrumbsFromPath: (path: string) => void;
}

const BreadcrumbContext = createContext<BreadcrumbContextType | undefined>(undefined);

export const BreadcrumbProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [breadcrumbs, setBreadcrumbs] = useState<BreadcrumbItem[]>([]);
  const router = useRouter();

  // Add a breadcrumb item
  const addBreadcrumb = (item: BreadcrumbItem) => {
    setBreadcrumbs(prev => {
      // Check if item already exists
      const exists = prev.find(b => b.id === item.id);
      if (exists) {
        return prev;
      }
      return [...prev, item];
    });
  };

  // Remove a breadcrumb item
  const removeBreadcrumb = (id: string) => {
    setBreadcrumbs(prev => prev.filter(b => b.id !== id));
  };

  // Clear all breadcrumbs
  const clearBreadcrumbs = () => {
    setBreadcrumbs([]);
  };

  // Update breadcrumbs based on current path
  const updateBreadcrumbsFromPath = (path: string) => {
    const pathSegments = path.split('/').filter(Boolean);
    const newBreadcrumbs: BreadcrumbItem[] = [];

    // Always start with home
    newBreadcrumbs.push({
      id: 'home',
      label: 'Home',
      path: '/dashboard',
      icon: 'HomeIcon',
      active: pathSegments.length === 0
    });

    // Build breadcrumbs from path segments
    let currentPath = '';
    pathSegments.forEach((segment, index) => {
      currentPath += `/${segment}`;
      
      // Convert segment to readable label
      const label = segment
        .split('-')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');

      newBreadcrumbs.push({
        id: segment,
        label,
        path: currentPath,
        active: index === pathSegments.length - 1
      });
    });

    setBreadcrumbs(newBreadcrumbs);
  };

  // Update breadcrumbs when route changes
  useEffect(() => {
    if (router.asPath) {
      updateBreadcrumbsFromPath(router.asPath);
    }
  }, [router.asPath]);

  return (
    <BreadcrumbContext.Provider value={{
      breadcrumbs,
      setBreadcrumbs,
      addBreadcrumb,
      removeBreadcrumb,
      clearBreadcrumbs,
      updateBreadcrumbsFromPath
    }}>
      {children}
    </BreadcrumbContext.Provider>
  );
};

export const useBreadcrumb = () => {
  const context = useContext(BreadcrumbContext);
  if (!context) {
    throw new Error('useBreadcrumb must be used within BreadcrumbProvider');
  }
  return context;
};
```

### **2. Enhanced Breadcrumb Component**

#### **Advanced Breadcrumb Component**
```typescript
// frontend/tailadmin-custom/src/components/navigation/AdvancedBreadcrumb.tsx
import React from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { 
  ChevronRightIcon, 
  HomeIcon, 
  ExternalLinkIcon 
} from '@heroicons/react/24/outline';
import { useBreadcrumb } from '../../contexts/BreadcrumbContext';

interface BreadcrumbProps {
  showHome?: boolean;
  maxItems?: number;
  className?: string;
}

export const AdvancedBreadcrumb: React.FC<BreadcrumbProps> = ({ 
  showHome = true, 
  maxItems = 5,
  className = ''
}) => {
  const { breadcrumbs } = useBreadcrumb();
  const router = useRouter();

  // Limit breadcrumbs to maxItems
  const limitedBreadcrumbs = breadcrumbs.slice(-maxItems);

  if (breadcrumbs.length === 0) {
    return null;
  }

  return (
    <nav className={`flex ${className}`} aria-label="Breadcrumb">
      <ol className="flex items-center space-x-2">
        {showHome && (
          <li>
            <Link
              href="/dashboard"
              className="text-gray-400 hover:text-gray-500 transition-colors"
            >
              <HomeIcon className="h-5 w-5" />
              <span className="sr-only">Home</span>
            </Link>
          </li>
        )}
        
        {limitedBreadcrumbs.map((item, index) => (
          <li key={item.id} className="flex items-center">
            <ChevronRightIcon className="h-4 w-4 text-gray-400 mx-2" />
            
            {item.external ? (
              <a
                href={item.path}
                target="_blank"
                rel="noopener noreferrer"
                className={`text-sm font-medium flex items-center space-x-1 ${
                  item.active
                    ? 'text-gray-900'
                    : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                <span>{item.label}</span>
                <ExternalLinkIcon className="h-3 w-3" />
              </a>
            ) : (
              <Link
                href={item.path}
                className={`text-sm font-medium transition-colors ${
                  item.active
                    ? 'text-gray-900 cursor-default'
                    : 'text-gray-500 hover:text-gray-700'
                }`}
                onClick={(e) => {
                  if (item.active) {
                    e.preventDefault();
                  }
                }}
              >
                {item.label}
              </Link>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
};
```

### **3. Breadcrumb Hook**

#### **Custom Breadcrumb Hook**
```typescript
// frontend/tailadmin-custom/src/hooks/useBreadcrumbNavigation.ts
import { useRouter } from 'next/router';
import { useEffect } from 'react';
import { useBreadcrumb } from '../contexts/BreadcrumbContext';

export const useBreadcrumbNavigation = () => {
  const router = useRouter();
  const { updateBreadcrumbsFromPath, addBreadcrumb, removeBreadcrumb } = useBreadcrumb();

  // Auto-update breadcrumbs on route change
  useEffect(() => {
    if (router.asPath) {
      updateBreadcrumbsFromPath(router.asPath);
    }
  }, [router.asPath, updateBreadcrumbsFromPath]);

  // Manual breadcrumb management
  const addCustomBreadcrumb = (label: string, path: string, icon?: string) => {
    addBreadcrumb({
      id: path,
      label,
      path,
      icon,
      active: false
    });
  };

  const setActiveBreadcrumb = (path: string) => {
    // Update the last breadcrumb to be active
    // This would typically be done through the context
  };

  return {
    addCustomBreadcrumb,
    setActiveBreadcrumb,
    removeBreadcrumb,
    currentPath: router.asPath
  };
};
```

### **4. Breadcrumb Service**

#### **Backend Breadcrumb Service**
```python
# backend/app_main/services/breadcrumb_service.py
from typing import List, Dict, Any
from django.urls import reverse, NoReverseMatch
from django.contrib.auth.models import Permission
from tenants.permissions import TenantPermission

class BreadcrumbService:
    """Service for managing breadcrumb navigation."""
    
    def __init__(self, user, tenant=None):
        self.user = user
        self.tenant = tenant or getattr(user, 'current_tenant', None)
    
    def get_breadcrumbs_for_path(self, path: str) -> List[Dict[str, Any]]:
        """Generate breadcrumbs for a given path."""
        breadcrumbs = []
        
        # Always start with home
        breadcrumbs.append({
            'id': 'home',
            'label': 'Home',
            'path': '/dashboard',
            'icon': 'HomeIcon',
            'active': False
        })
        
        # Parse path segments
        segments = path.strip('/').split('/')
        current_path = ''
        
        for i, segment in enumerate(segments):
            current_path += f'/{segment}'
            
            # Convert segment to readable label
            label = segment.replace('-', ' ').replace('_', ' ').title()
            
            # Check if this is the last segment (active)
            is_active = i == len(segments) - 1
            
            breadcrumbs.append({
                'id': segment,
                'label': label,
                'path': current_path,
                'active': is_active
            })
        
        return breadcrumbs
    
    def get_breadcrumbs_for_model(self, model_name: str, object_id: str = None) -> List[Dict[str, Any]]:
        """Generate breadcrumbs for a model view."""
        breadcrumbs = []
        
        # Add home
        breadcrumbs.append({
            'id': 'home',
            'label': 'Home',
            'path': '/dashboard',
            'icon': 'HomeIcon',
            'active': False
        })
        
        # Add model list
        breadcrumbs.append({
            'id': f'{model_name}-list',
            'label': f'{model_name.replace("_", " ").title()}',
            'path': f'/{model_name}',
            'active': object_id is None
        })
        
        # Add object detail if object_id provided
        if object_id:
            breadcrumbs.append({
                'id': f'{model_name}-detail',
                'label': f'{model_name.replace("_", " ").title()} Detail',
                'path': f'/{model_name}/{object_id}',
                'active': True
            })
        
        return breadcrumbs
    
    def get_breadcrumbs_for_action(self, model_name: str, action: str, object_id: str = None) -> List[Dict[str, Any]]:
        """Generate breadcrumbs for model actions (create, edit, delete)."""
        breadcrumbs = self.get_breadcrumbs_for_model(model_name, object_id)
        
        # Add action breadcrumb
        action_label = action.replace('_', ' ').title()
        breadcrumbs.append({
            'id': f'{model_name}-{action}',
            'label': action_label,
            'path': f'/{model_name}/{action}',
            'active': True
        })
        
        return breadcrumbs
```

### **5. Breadcrumb API Views**

#### **Breadcrumb API Endpoints**
```python
# backend/app_main/views/breadcrumb_views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from app_main.services.breadcrumb_service import BreadcrumbService

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_breadcrumbs_for_path(request):
    """Get breadcrumbs for a specific path."""
    try:
        path = request.GET.get('path', '/')
        breadcrumb_service = BreadcrumbService(request.user)
        breadcrumbs = breadcrumb_service.get_breadcrumbs_for_path(path)
        
        return Response({
            'success': True,
            'data': breadcrumbs
        })
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_breadcrumbs_for_model(request):
    """Get breadcrumbs for a model view."""
    try:
        model_name = request.GET.get('model')
        object_id = request.GET.get('object_id')
        
        if not model_name:
            return Response({
                'success': False,
                'error': 'Model name is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        breadcrumb_service = BreadcrumbService(request.user)
        breadcrumbs = breadcrumb_service.get_breadcrumbs_for_model(model_name, object_id)
        
        return Response({
            'success': True,
            'data': breadcrumbs
        })
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
```

### **6. Breadcrumb URLs**

#### **Breadcrumb URL Configuration**
```python
# backend/app_main/urls.py
from django.urls import path
from .views.breadcrumb_views import get_breadcrumbs_for_path, get_breadcrumbs_for_model

urlpatterns = [
    # ... other URLs ...
    path('api/breadcrumbs/path/', get_breadcrumbs_for_path, name='breadcrumbs-path'),
    path('api/breadcrumbs/model/', get_breadcrumbs_for_model, name='breadcrumbs-model'),
]
```

### **7. Breadcrumb Tests**

#### **Breadcrumb Service Tests**
```python
# backend/app_main/tests/test_breadcrumb_service.py
import pytest
from django.test import TestCase
from django.contrib.auth.models import User
from tenants.models import Client, TenantUser
from app_main.services.breadcrumb_service import BreadcrumbService

class BreadcrumbServiceTest(TestCase):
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
    
    def test_get_breadcrumbs_for_path(self):
        """Test generating breadcrumbs for a path."""
        service = BreadcrumbService(self.user, self.tenant)
        
        # Test simple path
        breadcrumbs = service.get_breadcrumbs_for_path('/users/list')
        self.assertEqual(len(breadcrumbs), 3)  # Home + users + list
        self.assertEqual(breadcrumbs[0]['label'], 'Home')
        self.assertEqual(breadcrumbs[1]['label'], 'Users')
        self.assertEqual(breadcrumbs[2]['label'], 'List')
        self.assertTrue(breadcrumbs[2]['active'])
    
    def test_get_breadcrumbs_for_model(self):
        """Test generating breadcrumbs for a model."""
        service = BreadcrumbService(self.user, self.tenant)
        
        # Test model list
        breadcrumbs = service.get_breadcrumbs_for_model('users')
        self.assertEqual(len(breadcrumbs), 2)  # Home + Users
        self.assertEqual(breadcrumbs[1]['label'], 'Users')
        self.assertTrue(breadcrumbs[1]['active'])
        
        # Test model detail
        breadcrumbs = service.get_breadcrumbs_for_model('users', '123')
        self.assertEqual(len(breadcrumbs), 3)  # Home + Users + Detail
        self.assertTrue(breadcrumbs[2]['active'])
    
    def test_get_breadcrumbs_for_action(self):
        """Test generating breadcrumbs for model actions."""
        service = BreadcrumbService(self.user, self.tenant)
        
        # Test create action
        breadcrumbs = service.get_breadcrumbs_for_action('users', 'create')
        self.assertEqual(len(breadcrumbs), 3)  # Home + Users + Create
        self.assertEqual(breadcrumbs[2]['label'], 'Create')
        self.assertTrue(breadcrumbs[2]['active'])
```

### **8. Breadcrumb Integration**

#### **Integration with Layout**
```typescript
// frontend/tailadmin-custom/src/components/layout/AppLayout.tsx
import React from 'react';
import { AdvancedBreadcrumb } from '../navigation/AdvancedBreadcrumb';
import { useBreadcrumb } from '../../contexts/BreadcrumbContext';

interface AppLayoutProps {
  children: React.ReactNode;
  showBreadcrumbs?: boolean;
}

export const AppLayout: React.FC<AppLayoutProps> = ({ 
  children, 
  showBreadcrumbs = true 
}) => {
  const { breadcrumbs } = useBreadcrumb();

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center">
              <h1 className="text-2xl font-bold text-gray-900">
                Dashboard
              </h1>
            </div>
          </div>
        </div>
      </header>

      {/* Breadcrumbs */}
      {showBreadcrumbs && breadcrumbs.length > 1 && (
        <div className="bg-white border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="py-4">
              <AdvancedBreadcrumb />
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        {children}
      </main>
    </div>
  );
};
```

### **9. Breadcrumb Styling**

#### **Tailwind CSS Classes for Breadcrumbs**
```css
/* Custom breadcrumb styles */
.breadcrumb-container {
  @apply flex items-center space-x-2 text-sm;
}

.breadcrumb-item {
  @apply text-gray-500 hover:text-gray-700 transition-colors;
}

.breadcrumb-item.active {
  @apply text-gray-900 cursor-default;
}

.breadcrumb-separator {
  @apply text-gray-400;
}

.breadcrumb-home {
  @apply text-gray-400 hover:text-gray-500 transition-colors;
}
```

### **10. Integration Checklist**

#### **Breadcrumb System Integration**
- [ ] **Breadcrumb Context**: Implemented with dynamic updates
- [ ] **Advanced Breadcrumb Component**: Created with external link support
- [ ] **Breadcrumb Hook**: Custom hook for breadcrumb management
- [ ] **Breadcrumb Service**: Backend service for breadcrumb generation
- [ ] **Breadcrumb API**: REST endpoints for breadcrumb data
- [ ] **Breadcrumb Tests**: Comprehensive test coverage
- [ ] **Layout Integration**: Breadcrumbs integrated into app layout
- [ ] **Path-based Generation**: Dynamic breadcrumbs from URL paths
- [ ] **Model-based Generation**: Breadcrumbs for model views
- [ ] **Action-based Generation**: Breadcrumbs for model actions

### **11. References**

- **Next.js Router**: [https://nextjs.org/docs/routing](https://nextjs.org/docs/routing)
- **React Context API**: [https://react.dev/reference/react/createContext](https://react.dev/reference/react/createContext)
- **Tailwind CSS**: [https://tailwindcss.com/docs](https://tailwindcss.com/docs)
- **Django URL Patterns**: [https://docs.djangoproject.com/en/4.2/topics/http/urls/](https://docs.djangoproject.com/en/4.2/topics/http/urls/) 