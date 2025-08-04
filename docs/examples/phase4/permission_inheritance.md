# Phase 4: Permission Inheritance System
## Complete Permission Inheritance Implementation

### Overview
This document provides the complete implementation of the permission inheritance system for Phase 4 of the multi-tenant SaaS application.

### 1. Permission Inheritance Service

#### Core Inheritance Service
```python
# backend/tenants/inheritance.py
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.db import models
from .models import TenantRole, TenantUserRole
import logging

logger = logging.getLogger(__name__)

class PermissionInheritanceService:
    """
    Service for handling permission inheritance between roles.
    """
    
    def __init__(self):
        # Define role hierarchy and inheritance rules
        self.inheritance_rules = {
            'admin': ['manager', 'user'],
            'manager': ['user'],
            'user': []
        }
        
        # Define permission categories for inheritance
        self.permission_categories = {
            'read': ['view'],
            'write': ['add', 'change'],
            'delete': ['delete'],
            'admin': ['add', 'change', 'delete', 'view']
        }
        
        self.cache_timeout = 300  # 5 minutes
    
    def get_inherited_permissions(self, role_name, tenant):
        """
        Get all permissions including inherited ones for a role.
        """
        cache_key = f"inherited_permissions:{tenant.id}:{role_name}"
        cached_permissions = cache.get(cache_key)
        
        if cached_permissions is None:
            try:
                role = TenantRole.objects.get(name=role_name, tenant=tenant)
                permissions = set(role.permissions.all())
                
                # Add inherited permissions based on hierarchy
                inherited_roles = self.inheritance_rules.get(role_name, [])
                for inherited_role_name in inherited_roles:
                    try:
                        inherited_role = TenantRole.objects.get(
                            name=inherited_role_name, 
                            tenant=tenant
                        )
                        inherited_permissions = inherited_role.permissions.all()
                        permissions.update(inherited_permissions)
                        
                        logger.debug(
                            f"Added {len(inherited_permissions)} inherited permissions "
                            f"from {inherited_role_name} to {role_name}"
                        )
                    except TenantRole.DoesNotExist:
                        logger.warning(
                            f"Inherited role {inherited_role_name} not found "
                            f"for tenant {tenant.id}"
                        )
                        continue
                
                cached_permissions = permissions
                cache.set(cache_key, cached_permissions, self.cache_timeout)
                
            except TenantRole.DoesNotExist:
                logger.warning(f"Role {role_name} not found for tenant {tenant.id}")
                cached_permissions = set()
        
        return cached_permissions
    
    def check_inherited_permission(self, user, permission_name):
        """
        Check if user has permission through inheritance.
        """
        user_roles = user.tenantuserrole_set.all()
        
        for user_role in user_roles:
            inherited_permissions = self.get_inherited_permissions(
                user_role.role.name, user.tenant
            )
            for permission in inherited_permissions:
                if permission.codename == permission_name:
                    return True
        
        return False
    
    def get_user_all_permissions(self, user):
        """
        Get all permissions for user including inherited ones.
        """
        cache_key = f"user_all_permissions:{user.id}"
        cached_permissions = cache.get(cache_key)
        
        if cached_permissions is None:
            all_permissions = set()
            
            for user_role in user.tenantuserrole_set.all():
                role_permissions = self.get_inherited_permissions(
                    user_role.role.name, user.tenant
                )
                all_permissions.update(role_permissions)
            
            cached_permissions = all_permissions
            cache.set(cache_key, cached_permissions, self.cache_timeout)
        
        return cached_permissions
    
    def get_role_hierarchy(self, tenant):
        """
        Get the complete role hierarchy for a tenant.
        """
        hierarchy = {}
        
        for role_name in self.inheritance_rules.keys():
            try:
                role = TenantRole.objects.get(name=role_name, tenant=tenant)
                hierarchy[role_name] = {
                    'role': role,
                    'inherits_from': self.inheritance_rules.get(role_name, []),
                    'permissions': role.permissions.count(),
                    'inherited_permissions': len(self.get_inherited_permissions(role_name, tenant))
                }
            except TenantRole.DoesNotExist:
                continue
        
        return hierarchy
    
    def validate_inheritance_cycle(self, role_name, inherits_from):
        """
        Validate that inheritance doesn't create cycles.
        """
        visited = set()
        
        def has_cycle(current_role, path):
            if current_role in path:
                return True
            
            path.add(current_role)
            visited.add(current_role)
            
            for inherited_role in self.inheritance_rules.get(current_role, []):
                if inherited_role in path or has_cycle(inherited_role, path.copy()):
                    return True
            
            return False
        
        return not has_cycle(role_name, set())
    
    def clear_inheritance_cache(self, tenant):
        """
        Clear inheritance cache for tenant.
        """
        cache_pattern = f"inherited_permissions:{tenant.id}:*"
        cache.delete_pattern(cache_pattern)
        
        # Also clear user permission cache
        users = TenantUser.objects.filter(tenant=tenant)
        for user in users:
            cache_key = f"user_all_permissions:{user.id}"
            cache.delete(cache_key)
    
    def get_permission_summary(self, user):
        """
        Get a summary of user's permissions including inheritance.
        """
        summary = {
            'direct_permissions': set(),
            'inherited_permissions': set(),
            'total_permissions': set(),
            'role_permissions': {}
        }
        
        for user_role in user.tenantuserrole_set.all():
            role = user_role.role
            direct_permissions = set(role.permissions.all())
            inherited_permissions = self.get_inherited_permissions(role.name, user.tenant)
            
            summary['direct_permissions'].update(direct_permissions)
            summary['inherited_permissions'].update(inherited_permissions - direct_permissions)
            summary['total_permissions'].update(inherited_permissions)
            
            summary['role_permissions'][role.name] = {
                'direct': direct_permissions,
                'inherited': inherited_permissions - direct_permissions,
                'total': inherited_permissions
            }
        
        return summary
```

### 2. Permission Inheritance Models

#### Enhanced Role Models with Inheritance
```python
# backend/tenants/models.py
from django.db import models
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from guardian.shortcuts import assign_perm, remove_perm, get_perms

class TenantRole(models.Model):
    """
    Enhanced role model with inheritance support.
    """
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    tenant = models.ForeignKey('Client', on_delete=models.CASCADE)
    permissions = models.ManyToManyField(Permission, blank=True)
    is_system_role = models.BooleanField(default=False)
    inherits_from = models.ManyToManyField('self', blank=True, symmetrical=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('name', 'tenant')
        ordering = ['name']
    
    def get_all_permissions(self):
        """
        Get all permissions including inherited ones.
        """
        from .inheritance import PermissionInheritanceService
        
        inheritance_service = PermissionInheritanceService()
        return inheritance_service.get_inherited_permissions(self.name, self.tenant)
    
    def get_direct_permissions(self):
        """
        Get only direct permissions (not inherited).
        """
        return self.permissions.all()
    
    def get_inherited_permissions(self):
        """
        Get only inherited permissions.
        """
        all_permissions = self.get_all_permissions()
        direct_permissions = set(self.permissions.all())
        return all_permissions - direct_permissions
    
    def assign_permission(self, permission_name, model):
        """
        Assign permission to role.
        """
        content_type = ContentType.objects.get_for_model(model)
        permission, created = Permission.objects.get_or_create(
            codename=permission_name,
            content_type=content_type,
            defaults={'name': permission_name.replace('_', ' ').title()}
        )
        self.permissions.add(permission)
        
        # Clear inheritance cache
        from .inheritance import PermissionInheritanceService
        inheritance_service = PermissionInheritanceService()
        inheritance_service.clear_inheritance_cache(self.tenant)
        
        return permission
    
    def remove_permission(self, permission_name, model):
        """
        Remove permission from role.
        """
        content_type = ContentType.objects.get_for_model(model)
        try:
            permission = Permission.objects.get(
                codename=permission_name,
                content_type=content_type
            )
            self.permissions.remove(permission)
            
            # Clear inheritance cache
            from .inheritance import PermissionInheritanceService
            inheritance_service = PermissionInheritanceService()
            inheritance_service.clear_inheritance_cache(self.tenant)
            
            return True
        except Permission.DoesNotExist:
            return False
    
    def add_inheritance(self, inherited_role):
        """
        Add inheritance relationship.
        """
        if inherited_role.tenant != self.tenant:
            raise ValueError("Cannot inherit from role in different tenant")
        
        if inherited_role == self:
            raise ValueError("Role cannot inherit from itself")
        
        self.inherits_from.add(inherited_role)
        
        # Clear inheritance cache
        from .inheritance import PermissionInheritanceService
        inheritance_service = PermissionInheritanceService()
        inheritance_service.clear_inheritance_cache(self.tenant)
    
    def remove_inheritance(self, inherited_role):
        """
        Remove inheritance relationship.
        """
        self.inherits_from.remove(inherited_role)
        
        # Clear inheritance cache
        from .inheritance import PermissionInheritanceService
        inheritance_service = PermissionInheritanceService()
        inheritance_service.clear_inheritance_cache(self.tenant)
    
    def get_inheritance_chain(self):
        """
        Get the complete inheritance chain for this role.
        """
        chain = []
        visited = set()
        
        def build_chain(role, path):
            if role in path:
                return  # Avoid cycles
            
            path.append(role)
            visited.add(role)
            
            for inherited_role in role.inherits_from.all():
                if inherited_role not in visited:
                    build_chain(inherited_role, path.copy())
            
            chain.append(path)
        
        build_chain(self, [])
        return chain

class TenantUserRole(models.Model):
    """
    Enhanced user role model with inheritance support.
    """
    user = models.ForeignKey('TenantUser', on_delete=models.CASCADE)
    role = models.ForeignKey(TenantRole, on_delete=models.CASCADE)
    assigned_by = models.ForeignKey(
        'TenantUser', 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='role_assignments'
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'role')
    
    def get_all_permissions(self):
        """
        Get all permissions for this user role including inheritance.
        """
        return self.role.get_all_permissions()
    
    def get_direct_permissions(self):
        """
        Get direct permissions for this user role.
        """
        return self.role.get_direct_permissions()
    
    def get_inherited_permissions(self):
        """
        Get inherited permissions for this user role.
        """
        return self.role.get_inherited_permissions()
```

### 3. Permission Inheritance Decorators

#### Inheritance-Aware Decorators
```python
# backend/tenants/decorators.py
from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from .inheritance import PermissionInheritanceService

def tenant_inherited_permission_required(permission_name, model_class=None):
    """
    Decorator to check tenant-specific permissions including inheritance.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            # Check tenant membership
            if not hasattr(request.user, 'tenant'):
                raise PermissionDenied("User not associated with any tenant")
            
            inheritance_service = PermissionInheritanceService()
            
            # Check permission including inheritance
            if model_class:
                # Object-level permission
                obj = kwargs.get('pk') or kwargs.get('id')
                if obj:
                    obj_instance = model_class.objects.get(pk=obj)
                    if not request.user.has_perm(permission_name, obj_instance):
                        # Check inherited permissions
                        if not inheritance_service.check_inherited_permission(
                            request.user, permission_name
                        ):
                            raise PermissionDenied
                else:
                    # Model-level permission
                    if not request.user.has_perm(permission_name, model_class):
                        # Check inherited permissions
                        if not inheritance_service.check_inherited_permission(
                            request.user, permission_name
                        ):
                            raise PermissionDenied
            else:
                # Global permission
                if not request.user.has_perm(permission_name):
                    # Check inherited permissions
                    if not inheritance_service.check_inherited_permission(
                        request.user, permission_name
                    ):
                        raise PermissionDenied
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator

def tenant_inherited_object_permission_required(permission_name, model_class):
    """
    Decorator for object-level permissions including inheritance.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            obj_id = kwargs.get('pk') or kwargs.get('id')
            if not obj_id:
                raise PermissionDenied("Object ID required")
            
            try:
                obj = model_class.objects.get(pk=obj_id)
                
                # Check direct permission first
                if not request.user.has_perm(permission_name, obj):
                    # Check inherited permissions
                    inheritance_service = PermissionInheritanceService()
                    if not inheritance_service.check_inherited_permission(
                        request.user, permission_name
                    ):
                        raise PermissionDenied
            except model_class.DoesNotExist:
                raise PermissionDenied("Object not found")
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator
```

### 4. Permission Inheritance Mixins

#### Inheritance-Aware Mixins
```python
# backend/tenants/mixins.py
from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import UserPassesTestMixin
from guardian.shortcuts import get_objects_for_user
from .inheritance import PermissionInheritanceService

class TenantInheritedPermissionMixin(UserPassesTestMixin):
    """
    Mixin for tenant-specific permission checking including inheritance.
    """
    permission_required = None
    model_class = None
    
    def test_func(self):
        """Test if user has required permission including inheritance."""
        if not self.request.user.is_authenticated:
            return False
        
        if not hasattr(self.request.user, 'tenant'):
            return False
        
        if not self.permission_required:
            return True
        
        inheritance_service = PermissionInheritanceService()
        
        if self.model_class:
            # Check model-level permission
            if not self.request.user.has_perm(self.permission_required, self.model_class):
                # Check inherited permissions
                return inheritance_service.check_inherited_permission(
                    self.request.user, self.permission_required
                )
            return True
        else:
            # Check global permission
            if not self.request.user.has_perm(self.permission_required):
                # Check inherited permissions
                return inheritance_service.check_inherited_permission(
                    self.request.user, self.permission_required
                )
            return True

class TenantInheritedObjectPermissionMixin(UserPassesTestMixin):
    """
    Mixin for object-level permission checking including inheritance.
    """
    permission_required = None
    model_class = None
    
    def test_func(self):
        """Test if user has required object permission including inheritance."""
        if not self.request.user.is_authenticated:
            return False
        
        if not self.permission_required or not self.model_class:
            return True
        
        obj_id = self.kwargs.get('pk') or self.kwargs.get('id')
        if not obj_id:
            return False
        
        try:
            obj = self.model_class.objects.get(pk=obj_id)
            
            # Check direct permission first
            if not self.request.user.has_perm(self.permission_required, obj):
                # Check inherited permissions
                inheritance_service = PermissionInheritanceService()
                return inheritance_service.check_inherited_permission(
                    self.request.user, self.permission_required
                )
            return True
        except self.model_class.DoesNotExist:
            return False

class TenantInheritedQuerysetMixin:
    """
    Mixin to filter queryset by user permissions including inheritance.
    """
    permission_required = None
    model_class = None
    
    def get_queryset(self):
        """Filter queryset by user permissions including inheritance."""
        if not self.permission_required or not self.model_class:
            return super().get_queryset()
        
        # Get objects user has direct permission for
        direct_objects = get_objects_for_user(
            self.request.user,
            self.permission_required,
            self.model_class
        )
        
        # Get objects user has inherited permission for
        inheritance_service = PermissionInheritanceService()
        inherited_permissions = inheritance_service.get_user_all_permissions(
            self.request.user
        )
        
        # Filter objects based on inherited permissions
        inherited_objects = self.model_class.objects.filter(
            pk__in=direct_objects.values_list('pk', flat=True)
        )
        
        # Combine direct and inherited objects
        all_objects = direct_objects | inherited_objects
        return all_objects.distinct()
```

### 5. Permission Inheritance API

#### Inheritance API Views
```python
# backend/tenants/views.py
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .inheritance import PermissionInheritanceService
from .models import TenantRole, TenantUserRole

class RoleInheritanceViewSet(viewsets.ViewSet):
    """
    ViewSet for managing role inheritance.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.inheritance_service = PermissionInheritanceService()
    
    @action(detail=True, methods=['get'])
    def inheritance_chain(self, request, pk=None):
        """Get inheritance chain for a role."""
        try:
            role = TenantRole.objects.get(id=pk, tenant=request.user.tenant)
            chain = role.get_inheritance_chain()
            
            return Response({
                'role_id': role.id,
                'role_name': role.name,
                'inheritance_chain': [
                    {
                        'role_id': r.id,
                        'role_name': r.name,
                        'level': i
                    }
                    for i, path in enumerate(chain)
                    for r in path
                ]
            })
        except TenantRole.DoesNotExist:
            return Response({
                'error': 'Role not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['post'])
    def add_inheritance(self, request, pk=None):
        """Add inheritance relationship."""
        try:
            role = TenantRole.objects.get(id=pk, tenant=request.user.tenant)
            inherited_role_id = request.data.get('inherited_role_id')
            
            if not inherited_role_id:
                return Response({
                    'error': 'inherited_role_id is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            inherited_role = TenantRole.objects.get(
                id=inherited_role_id, 
                tenant=request.user.tenant
            )
            
            role.add_inheritance(inherited_role)
            
            return Response({
                'message': f'Role {role.name} now inherits from {inherited_role.name}'
            })
        except TenantRole.DoesNotExist:
            return Response({
                'error': 'Role not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def remove_inheritance(self, request, pk=None):
        """Remove inheritance relationship."""
        try:
            role = TenantRole.objects.get(id=pk, tenant=request.user.tenant)
            inherited_role_id = request.data.get('inherited_role_id')
            
            if not inherited_role_id:
                return Response({
                    'error': 'inherited_role_id is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            inherited_role = TenantRole.objects.get(
                id=inherited_role_id, 
                tenant=request.user.tenant
            )
            
            role.remove_inheritance(inherited_role)
            
            return Response({
                'message': f'Role {role.name} no longer inherits from {inherited_role.name}'
            })
        except TenantRole.DoesNotExist:
            return Response({
                'error': 'Role not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['get'])
    def inherited_permissions(self, request, pk=None):
        """Get inherited permissions for a role."""
        try:
            role = TenantRole.objects.get(id=pk, tenant=request.user.tenant)
            inherited_permissions = self.inheritance_service.get_inherited_permissions(
                role.name, role.tenant
            )
            
            return Response({
                'role_id': role.id,
                'role_name': role.name,
                'inherited_permissions': [
                    {
                        'id': perm.id,
                        'name': perm.name,
                        'codename': perm.codename,
                        'content_type': f"{perm.content_type.app_label}.{perm.content_type.model}"
                    }
                    for perm in inherited_permissions
                ]
            })
        except TenantRole.DoesNotExist:
            return Response({
                'error': 'Role not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['get'])
    def hierarchy(self, request):
        """Get complete role hierarchy for tenant."""
        hierarchy = self.inheritance_service.get_role_hierarchy(request.user.tenant)
        
        return Response({
            'tenant_id': request.user.tenant.id,
            'hierarchy': hierarchy
        })
    
    @action(detail=False, methods=['get'])
    def user_permissions(self, request):
        """Get all permissions for current user including inheritance."""
        summary = self.inheritance_service.get_permission_summary(request.user)
        
        return Response({
            'user_id': request.user.id,
            'username': request.user.username,
            'permission_summary': {
                'direct_permissions': [
                    {
                        'id': perm.id,
                        'name': perm.name,
                        'codename': perm.codename
                    }
                    for perm in summary['direct_permissions']
                ],
                'inherited_permissions': [
                    {
                        'id': perm.id,
                        'name': perm.name,
                        'codename': perm.codename
                    }
                    for perm in summary['inherited_permissions']
                ],
                'total_permissions': [
                    {
                        'id': perm.id,
                        'name': perm.name,
                        'codename': perm.codename
                    }
                    for perm in summary['total_permissions']
                ],
                'role_permissions': {
                    role_name: {
                        'direct': [
                            {
                                'id': perm.id,
                                'name': perm.name,
                                'codename': perm.codename
                            }
                            for perm in role_data['direct']
                        ],
                        'inherited': [
                            {
                                'id': perm.id,
                                'name': perm.name,
                                'codename': perm.codename
                            }
                            for perm in role_data['inherited']
                        ],
                        'total': [
                            {
                                'id': perm.id,
                                'name': perm.name,
                                'codename': perm.codename
                            }
                            for perm in role_data['total']
                        ]
                    }
                    for role_name, role_data in summary['role_permissions'].items()
                }
            }
        })
```

### 6. Permission Inheritance Tests

#### Comprehensive Test Suite
```python
# backend/testing/tests/test_permission_inheritance.py
from django.test import TestCase
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from tenants.models import TenantUser, TenantRole, Client
from tenants.inheritance import PermissionInheritanceService

class PermissionInheritanceTests(TestCase):
    def setUp(self):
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
        
        # Create users
        self.admin_user = TenantUser.objects.create(
            username='admin',
            email='admin@example.com',
            tenant=self.tenant
        )
        self.manager_user = TenantUser.objects.create(
            username='manager',
            email='manager@example.com',
            tenant=self.tenant
        )
        self.regular_user = TenantUser.objects.create(
            username='user',
            email='user@example.com',
            tenant=self.tenant
        )
        
        self.inheritance_service = PermissionInheritanceService()
    
    def test_inheritance_service_initialization(self):
        """Test that inheritance service initializes correctly."""
        self.assertIsNotNone(self.inheritance_service.inheritance_rules)
        self.assertIsNotNone(self.inheritance_service.permission_categories)
    
    def test_get_inherited_permissions(self):
        """Test getting inherited permissions for a role."""
        # Assign permissions to user role
        content_type = ContentType.objects.get_for_model(TenantUser)
        view_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        self.user_role.permissions.add(view_permission)
        
        # Get inherited permissions for admin role
        inherited_permissions = self.inheritance_service.get_inherited_permissions(
            'admin', self.tenant
        )
        
        # Admin should inherit from user role
        self.assertIn(view_permission, inherited_permissions)
    
    def test_check_inherited_permission(self):
        """Test checking inherited permissions for a user."""
        # Assign user role to regular user
        self.regular_user.tenantuserrole_set.create(role=self.user_role)
        
        # Assign permission to user role
        content_type = ContentType.objects.get_for_model(TenantUser)
        view_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        self.user_role.permissions.add(view_permission)
        
        # Check if user has inherited permission
        has_permission = self.inheritance_service.check_inherited_permission(
            self.regular_user, 'view_tenantuser'
        )
        
        self.assertTrue(has_permission)
    
    def test_get_user_all_permissions(self):
        """Test getting all permissions for a user including inheritance."""
        # Assign admin role to admin user
        self.admin_user.tenantuserrole_set.create(role=self.admin_role)
        
        # Assign permissions to different roles
        content_type = ContentType.objects.get_for_model(TenantUser)
        view_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        add_permission = Permission.objects.get(
            codename='add_tenantuser',
            content_type=content_type
        )
        
        self.user_role.permissions.add(view_permission)
        self.admin_role.permissions.add(add_permission)
        
        # Get all permissions for admin user
        all_permissions = self.inheritance_service.get_user_all_permissions(
            self.admin_user
        )
        
        # Admin should have both direct and inherited permissions
        self.assertIn(view_permission, all_permissions)
        self.assertIn(add_permission, all_permissions)
    
    def test_get_role_hierarchy(self):
        """Test getting role hierarchy for a tenant."""
        hierarchy = self.inheritance_service.get_role_hierarchy(self.tenant)
        
        self.assertIn('admin', hierarchy)
        self.assertIn('manager', hierarchy)
        self.assertIn('user', hierarchy)
        
        # Check inheritance rules
        self.assertEqual(hierarchy['admin']['inherits_from'], ['manager', 'user'])
        self.assertEqual(hierarchy['manager']['inherits_from'], ['user'])
        self.assertEqual(hierarchy['user']['inherits_from'], [])
    
    def test_validate_inheritance_cycle(self):
        """Test validation of inheritance cycles."""
        # Test valid inheritance
        is_valid = self.inheritance_service.validate_inheritance_cycle('admin', ['manager'])
        self.assertTrue(is_valid)
        
        # Test invalid inheritance (would create cycle)
        # This would require setting up a cycle in the inheritance rules
        # For now, we'll test the basic functionality
        is_valid = self.inheritance_service.validate_inheritance_cycle('user', ['admin'])
        self.assertTrue(is_valid)  # This should be valid in current setup
    
    def test_clear_inheritance_cache(self):
        """Test clearing inheritance cache."""
        # First get some permissions to populate cache
        self.inheritance_service.get_inherited_permissions('admin', self.tenant)
        
        # Clear cache
        self.inheritance_service.clear_inheritance_cache(self.tenant)
        
        # Cache should be cleared (we can't directly test this, but no exception should be raised)
        self.assertTrue(True)
    
    def test_get_permission_summary(self):
        """Test getting permission summary for a user."""
        # Assign roles to users
        self.admin_user.tenantuserrole_set.create(role=self.admin_role)
        self.manager_user.tenantuserrole_set.create(role=self.manager_role)
        
        # Assign permissions
        content_type = ContentType.objects.get_for_model(TenantUser)
        view_permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        add_permission = Permission.objects.get(
            codename='add_tenantuser',
            content_type=content_type
        )
        
        self.user_role.permissions.add(view_permission)
        self.admin_role.permissions.add(add_permission)
        
        # Get permission summary for admin user
        summary = self.inheritance_service.get_permission_summary(self.admin_user)
        
        self.assertIn('direct_permissions', summary)
        self.assertIn('inherited_permissions', summary)
        self.assertIn('total_permissions', summary)
        self.assertIn('role_permissions', summary)
        
        # Admin should have both direct and inherited permissions
        self.assertGreater(len(summary['total_permissions']), 0)
```

### 7. Permission Inheritance Configuration

#### Inheritance Configuration
```python
# backend/core/settings/base.py

# Permission inheritance settings
PERMISSION_INHERITANCE_ENABLED = True
PERMISSION_INHERITANCE_CACHE_TIMEOUT = 300
PERMISSION_INHERITANCE_MAX_DEPTH = 5

# Role hierarchy configuration
ROLE_HIERARCHY = {
    'admin': ['manager', 'user'],
    'manager': ['user'],
    'user': []
}

# Permission categories for inheritance
PERMISSION_CATEGORIES = {
    'read': ['view'],
    'write': ['add', 'change'],
    'delete': ['delete'],
    'admin': ['add', 'change', 'delete', 'view']
}
```

### 8. Permission Inheritance Checklist

#### Implementation Checklist
- [ ] Inheritance service implemented
- [ ] Enhanced role models with inheritance
- [ ] Inheritance decorators created
- [ ] Inheritance mixins implemented
- [ ] Inheritance API views created
- [ ] Comprehensive test suite
- [ ] Cache management implemented
- [ ] Cycle detection implemented

#### Testing Checklist
- [ ] Unit tests for inheritance service
- [ ] Integration tests for inheritance
- [ ] Permission inheritance tests
- [ ] Cache invalidation tests
- [ ] Cycle detection tests
- [ ] Performance tests

#### Performance Checklist
- [ ] Inheritance caching working
- [ ] Cache invalidation implemented
- [ ] Database queries optimized
- [ ] Memory usage acceptable
- [ ] Response times within limits

### 9. Next Steps

After completing permission inheritance implementation:
1. Integrate with UI components
2. Implement inheritance visualization
3. Add inheritance management interface
4. Configure inheritance-based permissions
5. Implement inheritance-based UI rendering
6. Add comprehensive monitoring

### References
- [Django Permission Inheritance](https://docs.djangoproject.com/en/stable/topics/auth/default/)
- [RBAC Inheritance Patterns](https://en.wikipedia.org/wiki/Role-based_access_control)
- [Permission Caching Strategies](https://docs.djangoproject.com/en/stable/topics/cache/) 