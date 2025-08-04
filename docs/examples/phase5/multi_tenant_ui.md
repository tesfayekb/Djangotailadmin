# Phase 5: Multi-Tenant UI Customization
## Complete Multi-Tenant UI Implementation

### Overview
This document provides the complete implementation of multi-tenant UI customization for Phase 5 of the multi-tenant SaaS application.

### 1. Tenant Context and Theme Management

#### Tenant Context Implementation
```typescript
// frontend/tailadmin-custom/src/contexts/TenantContext.tsx
import React, { createContext, useContext, useEffect, useState } from 'react';
import { useAuth } from './AuthContext';

interface TenantTheme {
  primary: string;
  secondary: string;
  accent: string;
  background: string;
  surface: string;
  text: string;
  textSecondary: string;
  border: string;
  shadow: string;
}

interface TenantBranding {
  logo: string;
  name: string;
  favicon: string;
  description?: string;
  website?: string;
  email?: string;
  phone?: string;
}

interface Tenant {
  id: string;
  name: string;
  slug: string;
  theme: 'light' | 'dark' | 'blue' | 'green' | 'purple' | 'orange';
  branding: TenantBranding;
  settings: {
    allowCustomization: boolean;
    maxUsers: number;
    features: string[];
  };
  createdAt: string;
  updatedAt: string;
}

interface TenantContextType {
  tenant: Tenant | null;
  isLoading: boolean;
  error: string | null;
  updateTenant: (updates: Partial<Tenant>) => Promise<void>;
  getThemeColors: () => TenantTheme;
  getBranding: () => TenantBranding;
  refreshTenant: () => Promise<void>;
}

const TenantContext = createContext<TenantContextType | undefined>(undefined);

export const TenantProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isAuthenticated } = useAuth();
  const [tenant, setTenant] = useState<Tenant | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchTenant = async () => {
    if (!isAuthenticated || !user) {
      setTenant(null);
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch('/api/tenant/current/', {
        headers: {
          'Authorization': `Bearer ${user.token}`,
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error('Failed to fetch tenant information');
      }

      const tenantData = await response.json();
      setTenant(tenantData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch tenant');
      console.error('Error fetching tenant:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTenant();
  }, [isAuthenticated, user]);

  const getThemeColors = (): TenantTheme => {
    if (!tenant) {
      return getDefaultTheme();
    }

    switch (tenant.theme) {
      case 'dark':
        return {
          primary: 'bg-gray-800 text-white',
          secondary: 'bg-gray-700 text-gray-200',
          accent: 'bg-blue-600 text-white',
          background: 'bg-gray-900',
          surface: 'bg-gray-800',
          text: 'text-white',
          textSecondary: 'text-gray-300',
          border: 'border-gray-700',
          shadow: 'shadow-gray-900',
        };
      case 'light':
        return {
          primary: 'bg-white text-gray-900',
          secondary: 'bg-gray-100 text-gray-700',
          accent: 'bg-blue-600 text-white',
          background: 'bg-gray-50',
          surface: 'bg-white',
          text: 'text-gray-900',
          textSecondary: 'text-gray-600',
          border: 'border-gray-200',
          shadow: 'shadow-gray-200',
        };
      case 'blue':
        return {
          primary: 'bg-blue-600 text-white',
          secondary: 'bg-blue-500 text-white',
          accent: 'bg-blue-700 text-white',
          background: 'bg-blue-50',
          surface: 'bg-white',
          text: 'text-gray-900',
          textSecondary: 'text-gray-600',
          border: 'border-blue-200',
          shadow: 'shadow-blue-200',
        };
      case 'green':
        return {
          primary: 'bg-green-600 text-white',
          secondary: 'bg-green-500 text-white',
          accent: 'bg-green-700 text-white',
          background: 'bg-green-50',
          surface: 'bg-white',
          text: 'text-gray-900',
          textSecondary: 'text-gray-600',
          border: 'border-green-200',
          shadow: 'shadow-green-200',
        };
      case 'purple':
        return {
          primary: 'bg-purple-600 text-white',
          secondary: 'bg-purple-500 text-white',
          accent: 'bg-purple-700 text-white',
          background: 'bg-purple-50',
          surface: 'bg-white',
          text: 'text-gray-900',
          textSecondary: 'text-gray-600',
          border: 'border-purple-200',
          shadow: 'shadow-purple-200',
        };
      case 'orange':
        return {
          primary: 'bg-orange-600 text-white',
          secondary: 'bg-orange-500 text-white',
          accent: 'bg-orange-700 text-white',
          background: 'bg-orange-50',
          surface: 'bg-white',
          text: 'text-gray-900',
          textSecondary: 'text-gray-600',
          border: 'border-orange-200',
          shadow: 'shadow-orange-200',
        };
      default:
        return getDefaultTheme();
    }
  };

  const getDefaultTheme = (): TenantTheme => ({
    primary: 'bg-blue-600 text-white',
    secondary: 'bg-gray-100 text-gray-700',
    accent: 'bg-blue-700 text-white',
    background: 'bg-gray-50',
    surface: 'bg-white',
    text: 'text-gray-900',
    textSecondary: 'text-gray-600',
    border: 'border-gray-200',
    shadow: 'shadow-gray-200',
  });

  const getBranding = (): TenantBranding => {
    if (!tenant) {
      return {
        logo: '/default-logo.png',
        name: 'Default App',
        favicon: '/default-favicon.ico',
      };
    }

    return tenant.branding;
  };

  const updateTenant = async (updates: Partial<Tenant>) => {
    if (!tenant) {
      throw new Error('No tenant available');
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch(`/api/tenant/${tenant.id}/`, {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${user.token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(updates),
      });

      if (!response.ok) {
        throw new Error('Failed to update tenant');
      }

      const updatedTenant = await response.json();
      setTenant(updatedTenant);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update tenant');
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const refreshTenant = async () => {
    await fetchTenant();
  };

  return (
    <TenantContext.Provider value={{
      tenant,
      isLoading,
      error,
      updateTenant,
      getThemeColors,
      getBranding,
      refreshTenant,
    }}>
      {children}
    </TenantContext.Provider>
  );
};

export const useTenant = () => {
  const context = useContext(TenantContext);
  if (!context) {
    throw new Error('useTenant must be used within a TenantProvider');
  }
  return context;
};
```

#### Tenant Theme Hooks
```typescript
// frontend/tailadmin-custom/src/hooks/useTenantTheme.ts
import { useTenant } from '@/contexts/TenantContext';

export const useTenantTheme = () => {
  const { getThemeColors, getBranding } = useTenant();
  
  return {
    getThemeColors,
    getBranding,
    applyTheme: () => {
      const theme = getThemeColors();
      const branding = getBranding();
      
      // Apply CSS custom properties
      const root = document.documentElement;
      root.style.setProperty('--primary-color', theme.primary);
      root.style.setProperty('--secondary-color', theme.secondary);
      root.style.setProperty('--accent-color', theme.accent);
      root.style.setProperty('--background-color', theme.background);
      root.style.setProperty('--surface-color', theme.surface);
      root.style.setProperty('--text-color', theme.text);
      root.style.setProperty('--text-secondary-color', theme.textSecondary);
      root.style.setProperty('--border-color', theme.border);
      root.style.setProperty('--shadow-color', theme.shadow);
      
      // Update favicon
      const favicon = document.querySelector('link[rel="icon"]') as HTMLLinkElement;
      if (favicon) {
        favicon.href = branding.favicon;
      }
      
      // Update title
      document.title = branding.name;
    },
  };
};

export const useTenantBranding = () => {
  const { getBranding } = useTenant();
  
  return {
    branding: getBranding(),
    updateBranding: async (updates: Partial<ReturnType<typeof getBranding>>) => {
      // Implementation for updating branding
    },
  };
};
```

### 2. Tenant-Aware UI Components

#### Tenant-Aware Header
```typescript
// frontend/tailadmin-custom/src/components/ui/TenantHeader.tsx
import React from 'react';
import { useTenant } from '@/contexts/TenantContext';
import { useTenantTheme } from '@/hooks/useTenantTheme';
import { cn } from '@/lib/utils';

interface TenantHeaderProps {
  title?: string;
  subtitle?: string;
  actions?: React.ReactNode;
  className?: string;
  showBranding?: boolean;
  showUserMenu?: boolean;
}

export const TenantHeader: React.FC<TenantHeaderProps> = ({
  title,
  subtitle,
  actions,
  className = '',
  showBranding = true,
  showUserMenu = true,
}) => {
  const { tenant, isLoading } = useTenant();
  const { getBranding, getThemeColors } = useTenantTheme();
  const branding = getBranding();
  const theme = getThemeColors();

  if (isLoading) {
    return (
      <header className={cn('tenant-header loading', className)}>
        <div className="header-skeleton">
          <div className="skeleton-logo"></div>
          <div className="skeleton-title"></div>
          <div className="skeleton-actions"></div>
        </div>
      </header>
    );
  }

  return (
    <header className={cn(
      'tenant-header',
      theme.surface,
      theme.border,
      'border-b',
      className
    )}>
      <div className="header-container">
        <div className="header-left">
          {showBranding && (
            <div className="header-branding">
              <img
                src={branding.logo}
                alt={branding.name}
                className="header-logo"
              />
              <div className="header-brand-info">
                <h1 className={cn('header-brand-name', theme.text)}>
                  {branding.name}
                </h1>
                {branding.description && (
                  <p className={cn('header-brand-description', theme.textSecondary)}>
                    {branding.description}
                  </p>
                )}
              </div>
            </div>
          )}
          
          {(title || subtitle) && (
            <div className="header-content">
              {title && (
                <h1 className={cn('header-title', theme.text)}>
                  {title}
                </h1>
              )}
              {subtitle && (
                <p className={cn('header-subtitle', theme.textSecondary)}>
                  {subtitle}
                </p>
              )}
            </div>
          )}
        </div>
        
        <div className="header-right">
          {actions && (
            <div className="header-actions">
              {actions}
            </div>
          )}
          
          {showUserMenu && (
            <div className="header-user-menu">
              <UserMenu />
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

// User menu component
const UserMenu: React.FC = () => {
  const { user } = useAuth();
  const { getThemeColors } = useTenantTheme();
  const theme = getThemeColors();

  return (
    <div className="user-menu">
      <button className="user-menu-button">
        <img
          src={user?.avatar || '/default-avatar.png'}
          alt={user?.name || 'User'}
          className="user-avatar"
        />
        <span className={cn('user-name', theme.text)}>
          {user?.name || 'User'}
        </span>
      </button>
    </div>
  );
};
```

#### Tenant-Aware Sidebar
```typescript
// frontend/tailadmin-custom/src/components/ui/TenantSidebar.tsx
import React from 'react';
import { useTenant } from '@/contexts/TenantContext';
import { useTenantTheme } from '@/hooks/useTenantTheme';
import { cn } from '@/lib/utils';

interface SidebarItem {
  key: string;
  label: string;
  icon?: React.ReactNode;
  href: string;
  permission?: string;
  badge?: string | number;
  children?: SidebarItem[];
}

interface TenantSidebarProps {
  items: SidebarItem[];
  className?: string;
  collapsed?: boolean;
  onToggle?: () => void;
}

export const TenantSidebar: React.FC<TenantSidebarProps> = ({
  items,
  className = '',
  collapsed = false,
  onToggle,
}) => {
  const { tenant } = useTenant();
  const { getBranding, getThemeColors } = useTenantTheme();
  const branding = getBranding();
  const theme = getThemeColors();

  const renderSidebarItem = (item: SidebarItem) => {
    return (
      <div key={item.key} className="sidebar-item">
        <PermissionLink
          permission={item.permission || 'user.view'}
          to={item.href}
          className={cn('sidebar-link', theme.text)}
        >
          {item.icon && (
            <span className="sidebar-icon">
              {item.icon}
            </span>
          )}
          {!collapsed && (
            <>
              <span className="sidebar-label">{item.label}</span>
              {item.badge && (
                <span className="sidebar-badge">
                  {item.badge}
                </span>
              )}
            </>
          )}
        </PermissionLink>
        
        {item.children && !collapsed && (
          <div className="sidebar-children">
            {item.children.map(child => renderSidebarItem(child))}
          </div>
        )}
      </div>
    );
  };

  return (
    <aside className={cn(
      'tenant-sidebar',
      theme.surface,
      theme.border,
      'border-r',
      collapsed && 'sidebar-collapsed',
      className
    )}>
      <div className="sidebar-header">
        {!collapsed && (
          <div className="sidebar-branding">
            <img
              src={branding.logo}
              alt={branding.name}
              className="sidebar-logo"
            />
            <h2 className={cn('sidebar-brand-name', theme.text)}>
              {branding.name}
            </h2>
          </div>
        )}
        
        <button
          className="sidebar-toggle"
          onClick={onToggle}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? '→' : '←'}
        </button>
      </div>
      
      <nav className="sidebar-navigation">
        {items.map(renderSidebarItem)}
      </nav>
      
      <div className="sidebar-footer">
        <div className={cn('sidebar-tenant-info', theme.textSecondary)}>
          {!collapsed && (
            <>
              <p className="tenant-name">{tenant?.name}</p>
              <p className="tenant-plan">{tenant?.settings?.maxUsers} users</p>
            </>
          )}
        </div>
      </div>
    </aside>
  );
};
```

### 3. Tenant-Specific Customization Components

#### Tenant Branding Components
```typescript
// frontend/tailadmin-custom/src/components/ui/TenantBranding.tsx
import React from 'react';
import { useTenant } from '@/contexts/TenantContext';
import { useTenantTheme } from '@/hooks/useTenantTheme';
import { cn } from '@/lib/utils';

interface TenantLogoProps {
  size?: 'sm' | 'md' | 'lg' | 'xl';
  className?: string;
  showName?: boolean;
}

export const TenantLogo: React.FC<TenantLogoProps> = ({
  size = 'md',
  className = '',
  showName = true,
}) => {
  const { getBranding, getThemeColors } = useTenantTheme();
  const branding = getBranding();
  const theme = getThemeColors();

  const sizeClasses = {
    sm: 'h-6',
    md: 'h-8',
    lg: 'h-12',
    xl: 'h-16',
  };

  return (
    <div className={cn('tenant-logo', className)}>
      <img
        src={branding.logo}
        alt={branding.name}
        className={cn('logo-image', sizeClasses[size])}
      />
      {showName && (
        <span className={cn('logo-text', theme.text, sizeClasses[size])}>
          {branding.name}
        </span>
      )}
    </div>
  );
};

// Tenant favicon component
export const TenantFavicon: React.FC = () => {
  const { getBranding } = useTenantTheme();
  const branding = getBranding();

  React.useEffect(() => {
    const favicon = document.querySelector('link[rel="icon"]') as HTMLLinkElement;
    if (favicon) {
      favicon.href = branding.favicon;
    }
  }, [branding.favicon]);

  return null;
};

// Tenant title component
export const TenantTitle: React.FC<{
  suffix?: string;
  className?: string;
}> = ({ suffix, className = '' }) => {
  const { getBranding, getThemeColors } = useTenantTheme();
  const branding = getBranding();
  const theme = getThemeColors();

  React.useEffect(() => {
    const title = suffix ? `${branding.name} - ${suffix}` : branding.name;
    document.title = title;
  }, [branding.name, suffix]);

  return (
    <h1 className={cn('tenant-title', theme.text, className)}>
      {branding.name}
      {suffix && <span className="title-suffix"> - {suffix}</span>}
    </h1>
  );
};
```

#### Tenant Theme Components
```typescript
// frontend/tailadmin-custom/src/components/ui/TenantTheme.tsx
import React from 'react';
import { useTenant } from '@/contexts/TenantContext';
import { useTenantTheme } from '@/hooks/useTenantTheme';
import { cn } from '@/lib/utils';

interface TenantThemeProviderProps {
  children: React.ReactNode;
  className?: string;
}

export const TenantThemeProvider: React.FC<TenantThemeProviderProps> = ({
  children,
  className = '',
}) => {
  const { tenant } = useTenant();
  const { applyTheme } = useTenantTheme();

  React.useEffect(() => {
    applyTheme();
  }, [tenant?.theme]);

  return (
    <div className={cn('tenant-theme-provider', className)}>
      {children}
    </div>
  );
};

// Theme-aware container
export const TenantContainer: React.FC<{
  children: React.ReactNode;
  className?: string;
  variant?: 'primary' | 'secondary' | 'surface' | 'background';
}> = ({ children, className = '', variant = 'surface' }) => {
  const { getThemeColors } = useTenantTheme();
  const theme = getThemeColors();

  const variantClasses = {
    primary: theme.primary,
    secondary: theme.secondary,
    surface: theme.surface,
    background: theme.background,
  };

  return (
    <div className={cn('tenant-container', variantClasses[variant], className)}>
      {children}
    </div>
  );
};

// Theme-aware text component
export const TenantText: React.FC<{
  children: React.ReactNode;
  variant?: 'primary' | 'secondary' | 'accent';
  size?: 'xs' | 'sm' | 'base' | 'lg' | 'xl';
  className?: string;
}> = ({ children, variant = 'primary', size = 'base', className = '' }) => {
  const { getThemeColors } = useTenantTheme();
  const theme = getThemeColors();

  const variantClasses = {
    primary: theme.text,
    secondary: theme.textSecondary,
    accent: theme.accent,
  };

  const sizeClasses = {
    xs: 'text-xs',
    sm: 'text-sm',
    base: 'text-base',
    lg: 'text-lg',
    xl: 'text-xl',
  };

  return (
    <span className={cn(
      'tenant-text',
      variantClasses[variant],
      sizeClasses[size],
      className
    )}>
      {children}
    </span>
  );
};
```

### 4. Tenant Customization Settings

#### Tenant Settings Component
```typescript
// frontend/tailadmin-custom/src/components/settings/TenantSettings.tsx
import React, { useState } from 'react';
import { useTenant } from '@/contexts/TenantContext';
import { useTenantTheme } from '@/hooks/useTenantTheme';
import { cn } from '@/lib/utils';

interface TenantSettingsProps {
  className?: string;
}

export const TenantSettings: React.FC<TenantSettingsProps> = ({ className = '' }) => {
  const { tenant, updateTenant, isLoading } = useTenant();
  const { getThemeColors } = useTenantTheme();
  const theme = getThemeColors();
  
  const [settings, setSettings] = useState({
    theme: tenant?.theme || 'light',
    branding: tenant?.branding || {
      logo: '',
      name: '',
      favicon: '',
      description: '',
      website: '',
      email: '',
      phone: '',
    },
  });

  const handleThemeChange = async (newTheme: string) => {
    try {
      await updateTenant({ theme: newTheme as any });
      setSettings(prev => ({ ...prev, theme: newTheme }));
    } catch (error) {
      console.error('Failed to update theme:', error);
    }
  };

  const handleBrandingUpdate = async (updates: Partial<typeof settings.branding>) => {
    try {
      await updateTenant({ branding: { ...settings.branding, ...updates } });
      setSettings(prev => ({ 
        ...prev, 
        branding: { ...prev.branding, ...updates } 
      }));
    } catch (error) {
      console.error('Failed to update branding:', error);
    }
  };

  if (isLoading) {
    return (
      <div className={cn('settings-loading', className)}>
        <div className="loading-spinner">Loading settings...</div>
      </div>
    );
  }

  return (
    <div className={cn('tenant-settings', className)}>
      <div className="settings-section">
        <h2 className={cn('settings-title', theme.text)}>Theme Settings</h2>
        
        <div className="theme-options">
          {['light', 'dark', 'blue', 'green', 'purple', 'orange'].map(themeOption => (
            <button
              key={themeOption}
              className={cn(
                'theme-option',
                settings.theme === themeOption && 'theme-option-active'
              )}
              onClick={() => handleThemeChange(themeOption)}
            >
              <div className={`theme-preview theme-${themeOption}`}></div>
              <span className="theme-name">{themeOption}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="settings-section">
        <h2 className={cn('settings-title', theme.text)}>Branding Settings</h2>
        
        <div className="branding-form">
          <div className="form-group">
            <label className="form-label">Company Name</label>
            <input
              type="text"
              value={settings.branding.name}
              onChange={(e) => handleBrandingUpdate({ name: e.target.value })}
              className="form-input"
            />
          </div>
          
          <div className="form-group">
            <label className="form-label">Logo URL</label>
            <input
              type="url"
              value={settings.branding.logo}
              onChange={(e) => handleBrandingUpdate({ logo: e.target.value })}
              className="form-input"
            />
          </div>
          
          <div className="form-group">
            <label className="form-label">Favicon URL</label>
            <input
              type="url"
              value={settings.branding.favicon}
              onChange={(e) => handleBrandingUpdate({ favicon: e.target.value })}
              className="form-input"
            />
          </div>
          
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea
              value={settings.branding.description}
              onChange={(e) => handleBrandingUpdate({ description: e.target.value })}
              className="form-textarea"
              rows={3}
            />
          </div>
        </div>
      </div>
    </div>
  );
};
```

### 5. Tenant UI Tests

#### Component Tests
```typescript
// frontend/tailadmin-custom/src/components/__tests__/TenantUI.test.tsx
import { render, screen } from '@testing-library/react';
import { TenantHeader, TenantLogo } from '../ui/TenantHeader';
import { TenantProvider } from '@/contexts/TenantContext';
import { AuthProvider } from '@/contexts/AuthContext';

const renderWithProviders = (component: React.ReactNode) => {
  return render(
    <AuthProvider>
      <TenantProvider>
        {component}
      </TenantProvider>
    </AuthProvider>
  );
};

describe('Tenant UI Components', () => {
  test('TenantHeader renders with branding', () => {
    renderWithProviders(
      <TenantHeader showBranding={true} />
    );
    
    expect(screen.getByAltText('Default App')).toBeInTheDocument();
  });

  test('TenantLogo renders with correct size', () => {
    renderWithProviders(
      <TenantLogo size="lg" />
    );
    
    const logo = screen.getByAltText('Default App');
    expect(logo).toHaveClass('h-12');
  });

  test('TenantLogo shows name when requested', () => {
    renderWithProviders(
      <TenantLogo showName={true} />
    );
    
    expect(screen.getByText('Default App')).toBeInTheDocument();
  });
});
```

### 6. Multi-Tenant UI Checklist

#### Implementation Checklist
- [ ] Tenant context implemented
- [ ] Tenant theme management working
- [ ] Tenant branding components created
- [ ] Tenant-aware header working
- [ ] Tenant-aware sidebar working
- [ ] Tenant settings interface created
- [ ] Theme customization working
- [ ] Branding customization working

#### Customization Checklist
- [ ] Tenant-specific branding implemented
- [ ] Tenant-specific color schemes working
- [ ] Tenant-specific logos and images working
- [ ] Tenant-specific navigation customization working
- [ ] Tenant-specific dashboard customization working
- [ ] Tenant-specific form customization working
- [ ] Tenant-specific email templates working
- [ ] Tenant-specific notification customization working

#### Testing Checklist
- [ ] Component integration tests written
- [ ] Theme customization tests completed
- [ ] Branding customization tests implemented
- [ ] Multi-tenant isolation tests passed
- [ ] Performance tests for tenant customization
- [ ] Cross-browser compatibility tests completed
- [ ] Accessibility tests for tenant components
- [ ] E2E tests for tenant customization

### 7. Next Steps

After completing multi-tenant UI customization:
1. Implement responsive design components
2. Add accessibility features
3. Configure cross-browser compatibility
4. Implement performance optimization
5. Add comprehensive testing
6. Configure analytics integration

### References
- [React Context API](https://reactjs.org/docs/context.html)
- [CSS Custom Properties](https://developer.mozilla.org/en-US/docs/Web/CSS/Using_CSS_custom_properties)
- [Tailwind CSS Configuration](https://tailwindcss.com/docs/configuration)
- [Multi-Tenant UI Patterns](https://en.wikipedia.org/wiki/Multi-tenancy) 