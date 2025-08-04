import React from 'react';
import { render, screen } from '@testing-library/react';
import { PermissionAwareComponent, PermissionAwareButton, PermissionAwareCard } from '../ui/PermissionAwareComponent';
import { PermissionProvider } from '@/context/PermissionContext';
import { AuthProvider } from '@/context/AuthContext';
import { TenantProvider } from '@/context/TenantContext';

// Mock the permission context
const mockPermissionContext = {
  hasPermission: jest.fn(),
  hasRole: jest.fn(),
  hasAnyPermission: jest.fn(),
  hasAllPermissions: jest.fn(),
  permissions: [],
  roles: [],
  userRoles: [],
  isLoading: false,
  error: null,
  refreshPermissions: jest.fn()
};

// Mock the auth context
const mockAuthContext = {
  user: { id: '1', email: 'test@example.com', firstName: 'Test', lastName: 'User', isActive: true, tenantId: '1' },
  isAuthenticated: true,
  isLoading: false,
  login: jest.fn(),
  logout: jest.fn(),
  register: jest.fn(),
  refreshToken: jest.fn()
};

// Mock the tenant context
const mockTenantContext = {
  tenant: { id: '1', name: 'Test Tenant', domain: 'test.com', schemaName: 'test', isActive: true },
  isLoading: false,
  error: null,
  switchTenant: jest.fn(),
  updateTenantSettings: jest.fn()
};

// Test wrapper component
const TestWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AuthProvider>
    <TenantProvider>
      <PermissionProvider>
        {children}
      </PermissionProvider>
    </TenantProvider>
  </AuthProvider>
);

describe('PermissionAwareComponent', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('renders children when user has permission', () => {
    // Mock hasPermission to return true
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(true)
    });

    render(
      <TestWrapper>
        <PermissionAwareComponent permission="user.view">
          <div data-testid="test-content">Test Content</div>
        </PermissionAwareComponent>
      </TestWrapper>
    );
    
    expect(screen.getByTestId('test-content')).toBeInTheDocument();
  });

  test('does not render when user lacks permission', () => {
    // Mock hasPermission to return false
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(false)
    });

    render(
      <TestWrapper>
        <PermissionAwareComponent permission="admin.access">
          <div data-testid="test-content">Test Content</div>
        </PermissionAwareComponent>
      </TestWrapper>
    );
    
    expect(screen.queryByTestId('test-content')).not.toBeInTheDocument();
  });

  test('renders fallback when user lacks permission and showFallback is true', () => {
    // Mock hasPermission to return false
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(false)
    });

    render(
      <TestWrapper>
        <PermissionAwareComponent 
          permission="admin.access" 
          fallback={<div data-testid="fallback">Access Denied</div>}
          showFallback={true}
        >
          <div data-testid="test-content">Test Content</div>
        </PermissionAwareComponent>
      </TestWrapper>
    );
    
    expect(screen.getByTestId('fallback')).toBeInTheDocument();
    expect(screen.queryByTestId('test-content')).not.toBeInTheDocument();
  });
});

describe('PermissionAwareButton', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('renders button when user has permission', () => {
    // Mock hasPermission to return true
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(true)
    });

    render(
      <TestWrapper>
        <PermissionAwareButton permission="user.create">
          Create User
        </PermissionAwareButton>
      </TestWrapper>
    );
    
    expect(screen.getByText('Create User')).toBeInTheDocument();
  });

  test('does not render button when user lacks permission', () => {
    // Mock hasPermission to return false
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(false)
    });

    render(
      <TestWrapper>
        <PermissionAwareButton permission="admin.access">
          Admin Action
        </PermissionAwareButton>
      </TestWrapper>
    );
    
    expect(screen.queryByText('Admin Action')).not.toBeInTheDocument();
  });

  test('applies correct variant classes', () => {
    // Mock hasPermission to return true
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(true)
    });

    render(
      <TestWrapper>
        <PermissionAwareButton permission="user.create" variant="danger">
          Delete User
        </PermissionAwareButton>
      </TestWrapper>
    );
    
    const button = screen.getByText('Delete User');
    expect(button).toHaveClass('bg-destructive');
  });
});

describe('PermissionAwareCard', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('renders card when user has permission', () => {
    // Mock hasPermission to return true
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(true)
    });

    render(
      <TestWrapper>
        <PermissionAwareCard permission="user.view" title="User Management">
          <div data-testid="card-content">Card content</div>
        </PermissionAwareCard>
      </TestWrapper>
    );
    
    expect(screen.getByText('User Management')).toBeInTheDocument();
    expect(screen.getByTestId('card-content')).toBeInTheDocument();
  });

  test('does not render card when user lacks permission', () => {
    // Mock hasPermission to return false
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(false)
    });

    render(
      <TestWrapper>
        <PermissionAwareCard permission="admin.access" title="Admin Panel">
          <div data-testid="card-content">Admin content</div>
        </PermissionAwareCard>
      </TestWrapper>
    );
    
    expect(screen.queryByText('Admin Panel')).not.toBeInTheDocument();
    expect(screen.queryByTestId('card-content')).not.toBeInTheDocument();
  });

  test('renders card with subtitle', () => {
    // Mock hasPermission to return true
    jest.spyOn(require('@/context/PermissionContext'), 'usePermissions').mockReturnValue({
      ...mockPermissionContext,
      hasPermission: jest.fn().mockReturnValue(true)
    });

    render(
      <TestWrapper>
        <PermissionAwareCard 
          permission="user.view" 
          title="User Management"
          subtitle="Manage user accounts and permissions"
        >
          <div data-testid="card-content">Card content</div>
        </PermissionAwareCard>
      </TestWrapper>
    );
    
    expect(screen.getByText('User Management')).toBeInTheDocument();
    expect(screen.getByText('Manage user accounts and permissions')).toBeInTheDocument();
  });
}); 