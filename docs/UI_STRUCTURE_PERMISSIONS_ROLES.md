# UI Structure Permissions Roles Implementation
## Complete UI Structure with Permission-Based Rendering for Multi-Tenant SaaS

### Overview

This document provides the complete implementation details for UI structure with permission-based rendering and role management in the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `phases/PHASE_5_UI.md` - Phase 5 UI implementation
- `phases/PHASE_5_REVIEW_ENHANCEMENT.md` - Phase 5 review enhancement
- `features/UI_COMPONENTS_OVERVIEW.md` - UI components overview
- `features/NAVIGATION_OVERVIEW.md` - Navigation overview
- `features/UI_STRUCTURE_CORE.md` - UI structure core
- `RBAC_SYSTEM_DETAILED.md` - RBAC implementation details

### **🎨 UI Structure Architecture**

#### **Core Components**
1. **Permission Guards** - Component-level permission checking
2. **Role-Based Rendering** - UI elements based on user roles
3. **Navigation Guards** - Route-level permission protection
4. **Component Permissions** - Individual component access control
5. **Dynamic UI Elements** - Context-aware UI rendering

#### **Implementation Strategy**
```typescript
// frontend/tailadmin-custom/src/guards/PermissionGuard.tsx
import React from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { usePermissions } from '@/contexts/PermissionContext';

interface PermissionGuardProps {
  children: React.ReactNode;
  requiredPermission?: string;
  requiredRole?: string;
  fallback?: React.ReactNode;
}

export const PermissionGuard: React.FC<PermissionGuardProps> = ({
  children,
  requiredPermission,
  requiredRole,
  fallback = null
}) => {
  const { user } = useAuth();
  const { hasPermission, hasRole } = usePermissions();

  if (!user) return fallback;

  if (requiredPermission && !hasPermission(requiredPermission)) {
    return fallback;
  }

  if (requiredRole && !hasRole(requiredRole)) {
    return fallback;
  }

  return <>{children}</>;
};
```

### **🔐 Permission-Based Component System**

#### **Component Permission Implementation**
```typescript
// frontend/tailadmin-custom/src/components/admin/RoleManagement.tsx
import React from 'react';
import { PermissionGuard } from '@/guards/PermissionGuard';
import { RoleTable } from './RoleTable';
import { RoleForm } from './RoleForm';

export const RoleManagement: React.FC = () => {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">Role Management</h1>
      
      <PermissionGuard requiredPermission="view_roles">
        <RoleTable />
      </PermissionGuard>
      
      <PermissionGuard requiredPermission="add_role">
        <RoleForm />
      </PermissionGuard>
    </div>
  );
};
```

#### **Dynamic Navigation Implementation**
```typescript
// frontend/tailadmin-custom/src/components/layout/Navigation.tsx
import React from 'react';
import { usePermissions } from '@/contexts/PermissionContext';

export const Navigation: React.FC = () => {
  const { hasPermission, hasRole } = usePermissions();

  const navigationItems = [
    {
      label: 'Dashboard',
      path: '/dashboard',
      icon: 'dashboard',
      permission: 'view_dashboard'
    },
    {
      label: 'User Management',
      path: '/users',
      icon: 'users',
      permission: 'view_users',
      role: 'admin'
    },
    {
      label: 'Role Management',
      path: '/roles',
      icon: 'roles',
      permission: 'view_roles',
      role: 'admin'
    },
    {
      label: 'Settings',
      path: '/settings',
      icon: 'settings',
      permission: 'view_settings'
    }
  ];

  const filteredItems = navigationItems.filter(item => {
    if (item.permission && !hasPermission(item.permission)) return false;
    if (item.role && !hasRole(item.role)) return false;
    return true;
  });

  return (
    <nav className="bg-white shadow">
      <div className="max-w-7xl mx-auto px-4">
        <div className="flex justify-between h-16">
          <div className="flex">
            {filteredItems.map((item) => (
              <NavigationItem key={item.path} {...item} />
            ))}
          </div>
        </div>
      </div>
    </nav>
  );
};
```

### **🎯 Role-Based UI Rendering**

#### **Role-Specific Components**
```typescript
// frontend/tailadmin-custom/src/components/dashboard/DashboardWidgets.tsx
import React from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { AdminDashboard } from './AdminDashboard';
import { ManagerDashboard } from './ManagerDashboard';
import { UserDashboard } from './UserDashboard';

export const DashboardWidgets: React.FC = () => {
  const { user } = useAuth();

  const renderDashboard = () => {
    switch (user?.role?.name) {
      case 'admin':
        return <AdminDashboard />;
      case 'manager':
        return <ManagerDashboard />;
      case 'user':
        return <UserDashboard />;
      default:
        return <UserDashboard />;
    }
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {renderDashboard()}
    </div>
  );
};
```

#### **Permission Context Implementation**
```typescript
// frontend/tailadmin-custom/src/contexts/PermissionContext.tsx
import React, { createContext, useContext, useMemo } from 'react';
import { useAuth } from './AuthContext';

interface PermissionContextType {
  hasPermission: (permission: string) => boolean;
  hasRole: (role: string) => boolean;
  userPermissions: string[];
  userRoles: string[];
}

const PermissionContext = createContext<PermissionContextType | undefined>(undefined);

export const usePermissions = () => {
  const context = useContext(PermissionContext);
  if (!context) {
    throw new Error('usePermissions must be used within PermissionProvider');
  }
  return context;
};

export const PermissionProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();

  const userPermissions = useMemo(() => {
    if (!user?.role?.permissions) return [];
    return user.role.permissions.map(p => p.codename);
  }, [user]);

  const userRoles = useMemo(() => {
    if (!user?.role) return [];
    return [user.role.name];
  }, [user]);

  const hasPermission = (permission: string): boolean => {
    return userPermissions.includes(permission);
  };

  const hasRole = (role: string): boolean => {
    return userRoles.includes(role);
  };

  return (
    <PermissionContext.Provider value={{
      hasPermission,
      hasRole,
      userPermissions,
      userRoles
    }}>
      {children}
    </PermissionContext.Provider>
  );
};
```

### **🛡️ Route Protection System**

#### **Protected Route Implementation**
```typescript
// frontend/tailadmin-custom/src/guards/ProtectedRoute.tsx
import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { usePermissions } from '@/contexts/PermissionContext';

interface ProtectedRouteProps {
  children: React.ReactNode;
  requiredPermission?: string;
  requiredRole?: string;
  redirectTo?: string;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({
  children,
  requiredPermission,
  requiredRole,
  redirectTo = '/login'
}) => {
  const { user, isAuthenticated } = useAuth();
  const { hasPermission, hasRole } = usePermissions();
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to={redirectTo} state={{ from: location }} replace />;
  }

  if (requiredPermission && !hasPermission(requiredPermission)) {
    return <Navigate to="/unauthorized" replace />;
  }

  if (requiredRole && !hasRole(requiredRole)) {
    return <Navigate to="/unauthorized" replace />;
  }

  return <>{children}</>;
};
```

### **📊 UI Testing Implementation**

#### **Component Testing**
```typescript
// frontend/tailadmin-custom/src/components/__tests__/PermissionGuard.test.tsx
import React from 'react';
import { render, screen } from '@testing-library/react';
import { PermissionGuard } from '@/guards/PermissionGuard';
import { AuthProvider } from '@/contexts/AuthContext';
import { PermissionProvider } from '@/contexts/PermissionContext';

const mockUser = {
  id: 1,
  username: 'testuser',
  role: {
    name: 'admin',
    permissions: [
      { codename: 'view_users' },
      { codename: 'add_user' }
    ]
  }
};

describe('PermissionGuard', () => {
  it('renders children when user has required permission', () => {
    render(
      <AuthProvider>
        <PermissionProvider>
          <PermissionGuard requiredPermission="view_users">
            <div>Protected Content</div>
          </PermissionGuard>
        </PermissionProvider>
      </AuthProvider>
    );

    expect(screen.getByText('Protected Content')).toBeInTheDocument();
  });

  it('renders fallback when user lacks permission', () => {
    render(
      <AuthProvider>
        <PermissionProvider>
          <PermissionGuard 
            requiredPermission="delete_user"
            fallback={<div>Access Denied</div>}
          >
            <div>Protected Content</div>
          </PermissionGuard>
        </PermissionProvider>
      </AuthProvider>
    );

    expect(screen.getByText('Access Denied')).toBeInTheDocument();
    expect(screen.queryByText('Protected Content')).not.toBeInTheDocument();
  });
});
```

### **🔗 Cross-Reference Updates**

This document is referenced by:
- `features/UI_COMPONENTS_OVERVIEW.md` - UI components overview
- `features/NAVIGATION_OVERVIEW.md` - Navigation overview
- `features/UI_STRUCTURE_CORE.md` - UI structure core
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order
- `phases/PHASE_5_UI.md` - Phase 5 implementation

### **📋 Implementation Checklist**

#### **Phase 5 UI Implementation**
- [ ] Implement PermissionGuard component
- [ ] Create PermissionContext for state management
- [ ] Implement role-based component rendering
- [ ] Add protected route system
- [ ] Create dynamic navigation with permissions
- [ ] Implement component-level permission checking
- [ ] Add UI testing for permission components
- [ ] Integrate with RBAC system
- [ ] Create role-specific dashboard widgets
- [ ] Add permission-based form rendering

#### **Testing Requirements**
- [ ] Unit tests for PermissionGuard component
- [ ] Integration tests for permission context
- [ ] E2E tests for role-based navigation
- [ ] Component tests for role-specific rendering
- [ ] Route protection tests
- [ ] Permission checking tests
- [ ] UI accessibility tests with permissions

### **🎯 Success Criteria**

#### **UI Structure Requirements**
- [ ] Permission-based component rendering
- [ ] Role-based navigation system
- [ ] Protected route implementation
- [ ] Dynamic UI element rendering
- [ ] Component-level permission guards
- [ ] Context-based permission management
- [ ] Comprehensive UI testing
- [ ] Accessibility compliance with permissions

This UI structure implementation provides the foundation for permission-based rendering and role management across the multi-tenant SaaS application, ensuring secure and context-aware user interfaces. 