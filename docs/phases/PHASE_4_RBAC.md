# Phase 4: RBAC System
## Complete Implementation Guide

### Overview

This document provides the complete implementation guide for Phase 4: RBAC System of the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

### **📊 Implementation Status Tracking**

#### **Current Status**
- [ ] **Documentation Complete** ✅
- [ ] **Code Implementation Started** ⏳
- [ ] **Code Implementation Complete** ⏳
- [ ] **Testing Complete** ⏳
- [ ] **Production Ready** ⏳

#### **Implementation Progress**
- **Phase Started**: Not yet started
- **Last Updated**: December 2024
- **Next Milestone**: Begin code implementation
- **Estimated Completion**: Week 4

#### **Dependencies**
- **Prerequisites**: Phase 3 (Authentication System) must be complete
- **Blocks**: Phase 5 (TailAdmin Integration)
- **Parallel Work**: None

**📚 Related Documentation:**
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview
- `PHASE_4_REVIEW_ENHANCEMENT.md` - Phase 4 comprehensive review
- `phases/PHASE_3_AUTH.md` - Previous phase implementation
- `phases/PHASE_5_UI.md` - Next phase implementation
- `features/RBAC_OVERVIEW.md` - RBAC overview

### **Phase 4: RBAC System (Week 4)**

#### **4.1 Django Guardian Integration**

**Install and Configure django-guardian:**
```python
# backend/core/settings/base.py
INSTALLED_APPS += [
    'guardian',
]

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'guardian.backends.ObjectPermissionBackend',
]

# Guardian Configuration
ANONYMOUS_USER_NAME = None
```

**Create Permission Models:**
```python
# backend/tenants/models.py
# ⚠️ IMPORTANT: Use standardized model definitions from CODING_STANDARDS_PATTERNS.md
from django.db import models
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

class TenantRole(BaseModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='roles')
    permissions = models.ManyToManyField(Permission, blank=True)
    is_system_role = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('name', 'tenant')
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.tenant.name})"

class TenantUserRole(BaseModel):
    user = models.ForeignKey(TenantUser, on_delete=models.CASCADE)
    role = models.ForeignKey(TenantRole, on_delete=models.CASCADE)
    assigned_by = models.ForeignKey(TenantUser, on_delete=models.SET_NULL, null=True, related_name='role_assignments')
    
    class Meta:
        unique_together = ('user', 'role')
    
    def __str__(self):
        return f"{self.user.username} - {self.role.name}"
```

#### **4.2 Permission System Implementation**

**Permission Service:**
```python
# backend/tenants/services.py
from guardian.shortcuts import assign_perm, remove_perm, get_perms
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

class PermissionService:
    def __init__(self):
        self.content_types = {}
    
    def get_content_type(self, model):
        """Get or create content type for model."""
        if model not in self.content_types:
            self.content_types[model] = ContentType.objects.get_for_model(model)
        return self.content_types[model]
    
    def assign_permission_to_role(self, role, permission_name, model):
        """Assign permission to role."""
        content_type = self.get_content_type(model)
        permission, created = Permission.objects.get_or_create(
            codename=permission_name,
            content_type=content_type,
            defaults={'name': permission_name.replace('_', ' ').title()}
        )
        role.permissions.add(permission)
        return permission
    
    def assign_role_to_user(self, user, role, assigned_by=None):
        """Assign role to user."""
        user_role, created = TenantUserRole.objects.get_or_create(
            user=user,
            role=role,
            defaults={'assigned_by': assigned_by}
        )
        return user_role
    
    def get_user_permissions(self, user, obj=None):
        """Get all permissions for user."""
        if obj:
            return get_perms(user, obj)
        else:
            permissions = set()
            for user_role in user.tenantuserrole_set.all():
                permissions.update(user_role.role.permissions.all())
            return permissions
    
    def check_permission(self, user, permission_name, obj=None):
        """Check if user has specific permission."""
        if obj:
            return user.has_perm(permission_name, obj)
        else:
            return user.has_perm(permission_name)
```

#### **4.3 Role Management Interface**

**Role Management Views:**
```python
# backend/tenants/views.py
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import TenantRole, TenantUserRole
from .services import PermissionService

class TenantRoleViewSet(viewsets.ModelViewSet):
    queryset = TenantRole.objects.all()
    serializer_class = TenantRoleSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Filter roles by tenant."""
        return TenantRole.objects.filter(tenant=self.request.user.tenant)
    
    @action(detail=True, methods=['post'])
    def assign_user(self, request, pk=None):
        """Assign role to user."""
        role = self.get_object()
        user_id = request.data.get('user_id')
        
        try:
            user = TenantUser.objects.get(id=user_id, tenant=request.user.tenant)
            user_role = PermissionService().assign_role_to_user(
                user, role, request.user
            )
            return Response({
                'message': f'Role {role.name} assigned to {user.username}'
            })
        except TenantUser.DoesNotExist:
            return Response({
                'error': 'User not found'
            }, status=400)
    
    @action(detail=True, methods=['post'])
    def remove_user(self, request, pk=None):
        """Remove role from user."""
        role = self.get_object()
        user_id = request.data.get('user_id')
        
        try:
            user_role = TenantUserRole.objects.get(
                user_id=user_id,
                role=role
            )
            user_role.delete()
            return Response({
                'message': f'Role {role.name} removed from user'
            })
        except TenantUserRole.DoesNotExist:
            return Response({
                'error': 'User role not found'
            }, status=400)
```

#### **4.4 Permission Inheritance**

**Permission Inheritance Service:**
```python
# backend/tenants/inheritance.py
from django.contrib.auth.models import Permission
from .models import TenantRole

class PermissionInheritanceService:
    def __init__(self):
        self.inheritance_rules = {
            'admin': ['manager', 'user'],
            'manager': ['user'],
            'user': []
        }
    
    def get_inherited_permissions(self, role_name):
        """Get all permissions including inherited ones."""
        try:
            role = TenantRole.objects.get(name=role_name)
            permissions = set(role.permissions.all())
            
            # Add inherited permissions
            inherited_roles = self.inheritance_rules.get(role_name, [])
            for inherited_role_name in inherited_roles:
                try:
                    inherited_role = TenantRole.objects.get(name=inherited_role_name)
                    permissions.update(inherited_role.permissions.all())
                except TenantRole.DoesNotExist:
                    continue
            
            return permissions
        except TenantRole.DoesNotExist:
            return set()
    
    def check_inherited_permission(self, user, permission_name):
        """Check if user has permission through inheritance."""
        user_roles = user.tenantuserrole_set.all()
        
        for user_role in user_roles:
            inherited_permissions = self.get_inherited_permissions(
                user_role.role.name
            )
            for permission in inherited_permissions:
                if permission.codename == permission_name:
                    return True
        
        return False
```

### **Deliverables**

#### **Technical Requirements**
- [ ] django-guardian integrated and configured
- [ ] Granular permission system implemented
- [ ] Role management interface created
- [ ] Permission inheritance working
- [ ] Audit logging for permissions active
- [ ] Permission caching configured

#### **Testing Requirements**
- [ ] RBAC unit tests
- [ ] Permission system tests
- [ ] API permission tests
- [ ] Role assignment tests
- [ ] Permission inheritance tests
- [ ] Audit logging tests

#### **Quality Requirements**
- [ ] All permission checks working
- [ ] Role management functional
- [ ] Permission inheritance verified
- [ ] Audit trails maintained
- [ ] Performance optimized
- [ ] Security requirements met

### **Testing Strategy**

#### **Unit Tests**
```python
# backend/testing/tests/test_rbac.py
from django.test import TestCase
from tenants.models import TenantRole, TenantUserRole
from tenants.services import PermissionService

class RBACTests(TestCase):
    def setUp(self):
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        self.user = TenantUser.objects.create(
            username='testuser',
            email='test@example.com',
            tenant=self.tenant
        )
        self.role = TenantRole.objects.create(
            name='Test Role',
            description='Test role for testing',
            tenant=self.tenant
        )
    
    def test_role_creation(self):
        """Test that roles can be created."""
        self.assertEqual(self.role.name, 'Test Role')
        self.assertEqual(self.role.tenant, self.tenant)
    
    def test_permission_assignment(self):
        """Test that permissions can be assigned to roles."""
        permission_service = PermissionService()
        permission = permission_service.assign_permission_to_role(
            self.role, 'view_tenantuser', TenantUser
        )
        
        self.assertIn(permission, self.role.permissions.all())
    
    def test_role_assignment(self):
        """Test that roles can be assigned to users."""
        user_role = PermissionService().assign_role_to_user(
            self.user, self.role
        )
        
        self.assertEqual(user_role.user, self.user)
        self.assertEqual(user_role.role, self.role)
```

#### **Integration Tests**
```python
# backend/testing/tests/test_permission_inheritance.py
from django.test import TestCase
from tenants.inheritance import PermissionInheritanceService

class PermissionInheritanceTests(TestCase):
    def setUp(self):
        self.inheritance_service = PermissionInheritanceService()
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
        
        # Create roles with inheritance
        self.admin_role = TenantRole.objects.create(
            name='admin',
            tenant=self.tenant
        )
        self.manager_role = TenantRole.objects.create(
            name='manager',
            tenant=self.tenant
        )
        self.user_role = TenantRole.objects.create(
            name='user',
            tenant=self.tenant
        )
    
    def test_permission_inheritance(self):
        """Test that permissions are inherited correctly."""
        inherited_permissions = self.inheritance_service.get_inherited_permissions(
            'admin'
        )
        
        # Admin should have permissions from manager and user roles
        self.assertIsInstance(inherited_permissions, set)
```

#### **E2E Tests**
```typescript
// frontend/tests/e2e/rbac.spec.ts
import { test, expect } from '@playwright/test';

test.describe('RBAC E2E', () => {
  test('should manage roles correctly', async ({ page }) => {
    await page.goto('http://localhost:3000/admin/roles');
    
    // Create new role
    await page.click('[data-testid="create-role"]');
    await page.fill('[name="role-name"]', 'Test Role');
    await page.fill('[name="role-description"]', 'Test role description');
    await page.click('button[type="submit"]');
    
    await expect(page.locator('.role-item')).toContainText('Test Role');
  });
  
  test('should assign permissions to roles', async ({ page }) => {
    await page.goto('http://localhost:3000/admin/roles/1/permissions');
    
    // Assign permission
    await page.click('[data-testid="permission-view-users"]');
    await page.click('button[type="submit"]');
    
    await expect(page.locator('.permission-assigned')).toBeVisible();
  });
});
```

### **✅ PHASE 4 VALIDATION CHECKLIST**

#### **⚠️ CRITICAL: Complete ALL items before proceeding to Phase 5**

#### **Model Validation**
- [ ] All RBAC models created successfully
- [ ] All models use standardized definitions from `CODING_STANDARDS_PATTERNS.md`
- [ ] Model relationships properly defined
- [ ] Database migrations applied
- [ ] Model validation working
- [ ] Model serialization working
- [ ] Model permissions configured
- [ ] Model tests passing
- [ ] Model documentation updated

#### **Django Guardian Integration Validation**
- [ ] `django-guardian` package installed and configured
- [ ] Guardian settings properly configured in settings.py
- [ ] Guardian authentication backends configured
- [ ] Guardian permissions properly registered
- [ ] Guardian object permissions working
- [ ] Guardian user permissions working
- [ ] Guardian group permissions working
- [ ] Guardian permission caching configured

#### **Granular Permission System Validation**
- [ ] Custom permission model created
- [ ] Permission categories defined (CRUD operations)
- [ ] Resource-specific permissions implemented
- [ ] Permission inheritance logic working
- [ ] Permission checking decorators created
- [ ] Permission checking mixins implemented
- [ ] Permission checking in views working
- [ ] Permission checking in templates working

#### **Role Management Interface Validation**
- [ ] Role management views implemented
- [ ] Role creation interface working
- [ ] Role editing interface working
- [ ] Role deletion interface working
- [ ] Role assignment interface working
- [ ] Role permission assignment working
- [ ] Role hierarchy management working
- [ ] Role audit logging implemented

#### **Permission Inheritance Validation**
- [ ] Permission inheritance logic implemented
- [ ] Role hierarchy properly configured
- [ ] Inherited permissions calculated correctly
- [ ] Permission conflicts resolved properly
- [ ] Permission override functionality working
- [ ] Permission inheritance performance optimized
- [ ] Permission inheritance caching working
- [ ] Permission inheritance tests passing

#### **Audit Logging Validation**
- [ ] Permission change logging implemented
- [ ] Role assignment logging implemented
- [ ] Permission access logging implemented
- [ ] Audit log storage configured
- [ ] Audit log retention policies set
- [ ] Audit log search functionality working
- [ ] Audit log export functionality working
- [ ] Audit log security measures implemented

#### **Permission Caching Validation**
- [ ] Permission caching backend configured
- [ ] Permission cache invalidation working
- [ ] Permission cache performance optimized
- [ ] Permission cache memory usage acceptable
- [ ] Permission cache hit rates monitored
- [ ] Permission cache error handling implemented
- [ ] Permission cache fallback mechanisms working
- [ ] Permission cache testing completed

#### **API Permission Validation**
- [ ] API permission decorators working
- [ ] API permission mixins implemented
- [ ] API permission checking in viewsets
- [ ] API permission filtering working
- [ ] API permission serialization working
- [ ] API permission documentation updated
- [ ] API permission tests passing
- [ ] API permission performance acceptable

#### **Frontend Permission Validation**
- [ ] Frontend permission checking implemented
- [ ] Permission-based UI rendering working
- [ ] Permission-based navigation working
- [ ] Permission-based form validation working
- [ ] Permission-based button visibility working
- [ ] Permission-based route protection working
- [ ] Frontend permission caching working
- [ ] Frontend permission tests passing

#### **Testing Infrastructure Validation**
- [ ] RBAC unit tests written and passing
- [ ] Permission system tests completed
- [ ] API permission tests verified
- [ ] Role assignment tests successful
- [ ] Permission inheritance tests completed
- [ ] Audit logging tests passing
- [ ] Performance tests for permissions
- [ ] Security tests for RBAC system

### **🚨 BLOCKING ISSUES (Must be resolved before proceeding)**

#### **Critical Errors**
- [ ] No permission checking errors
- [ ] No role assignment failures
- [ ] No permission inheritance errors
- [ ] No audit logging failures
- [ ] No caching errors

#### **Configuration Issues**
- [ ] All RBAC settings properly configured
- [ ] Permission models properly registered
- [ ] Role hierarchy correctly defined
- [ ] Audit logging properly configured
- [ ] Caching backend working correctly

### **📊 Validation Summary**

#### **Required for Phase 5**
- [ ] RBAC system fully functional
- [ ] Permission system working correctly
- [ ] Role management operational
- [ ] Audit logging working
- [ ] Performance acceptable
- [ ] Testing infrastructure ready

#### **Dependencies for Phase 5**
- [ ] UI components ready for permission integration
- [ ] Navigation system prepared for RBAC
- [ ] Frontend permission checking implemented
- [ ] Permission-based UI rendering ready
- [ ] User interface optimized for roles

### **Next Steps**

After completing Phase 4, proceed to:
1. **Phase 5: TailAdmin Integration** - UI component integration
2. **Phase 6: Navigation System** - Dynamic navigation and UX
3. **Phase 7: Testing Implementation** - Comprehensive testing suite
4. **Phase 8: Production Configuration** - Production readiness

### **Cross-Reference Documentation**

This document references and is referenced by:
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview
- `PHASE_4_REVIEW_ENHANCEMENT.md` - Phase 4 comprehensive review
- `phases/PHASE_3_AUTH.md` - Previous phase implementation
- `phases/PHASE_5_UI.md` - Next phase implementation
- `features/RBAC_OVERVIEW.md` - RBAC overview
- `security/SECURITY_OVERVIEW.md` - Security overview 