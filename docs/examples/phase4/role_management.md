# Phase 4: Role Management Interface
## Complete Role Management System Implementation

### Overview
This document provides the complete implementation of the role management interface for Phase 4 of the multi-tenant SaaS application.

### 1. Role Management Views

#### Role Management ViewSet
```python
# backend/tenants/views.py
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from .models import TenantRole, TenantUserRole, TenantUser
from .serializers import (
    TenantRoleSerializer, 
    TenantUserRoleSerializer,
    RolePermissionSerializer
)
from .services import PermissionService
from .role_service import RoleManagementService
from .audit import PermissionAuditService

class TenantRoleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing tenant roles.
    """
    queryset = TenantRole.objects.all()
    serializer_class = TenantRoleSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.permission_service = PermissionService()
        self.role_service = RoleManagementService()
        self.audit_service = PermissionAuditService()
    
    def get_queryset(self):
        """Filter roles by tenant."""
        return TenantRole.objects.filter(tenant=self.request.user.tenant)
    
    def perform_create(self, serializer):
        """Create role with audit logging."""
        role = serializer.save(tenant=self.request.user.tenant)
        self.audit_service.log_role_creation(role, self.request.user)
    
    def perform_update(self, serializer):
        """Update role with audit logging."""
        old_data = {
            'name': serializer.instance.name,
            'description': serializer.instance.description
        }
        role = serializer.save()
        
        changes = {
            'old': old_data,
            'new': {
                'name': role.name,
                'description': role.description
            }
        }
        self.audit_service.log_role_update(role, self.request.user, changes)
    
    def perform_destroy(self, instance):
        """Delete role with audit logging."""
        role_name = instance.name
        tenant_id = instance.tenant.id
        self.audit_service.log_role_deletion(role_name, tenant_id, self.request.user)
        instance.delete()
    
    @action(detail=True, methods=['post'])
    def assign_user(self, request, pk=None):
        """Assign role to user."""
        role = self.get_object()
        user_id = request.data.get('user_id')
        
        if not user_id:
            return Response({
                'error': 'user_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = TenantUser.objects.get(id=user_id, tenant=request.user.tenant)
            user_role = self.permission_service.assign_role_to_user(
                user, role, request.user
            )
            
            # Log the assignment
            self.audit_service.log_permission_assignment(
                user, role, request.user
            )
            
            return Response({
                'message': f'Role {role.name} assigned to {user.username}',
                'user_role_id': user_role.id
            })
        except TenantUser.DoesNotExist:
            return Response({
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def remove_user(self, request, pk=None):
        """Remove role from user."""
        role = self.get_object()
        user_id = request.data.get('user_id')
        
        if not user_id:
            return Response({
                'error': 'user_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = TenantUser.objects.get(id=user_id, tenant=request.user.tenant)
            result = self.permission_service.remove_role_from_user(user, role)
            
            if result:
                # Log the removal
                self.audit_service.log_permission_removal(
                    user, role, request.user
                )
                
                return Response({
                    'message': f'Role {role.name} removed from {user.username}'
                })
            else:
                return Response({
                    'error': 'Role not assigned to user'
                }, status=status.HTTP_400_BAD_REQUEST)
        except TenantUser.DoesNotExist:
            return Response({
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['get'])
    def users(self, request, pk=None):
        """Get users assigned to role."""
        role = self.get_object()
        user_roles = TenantUserRole.objects.filter(role=role).select_related('user')
        
        serializer = TenantUserRoleSerializer(user_roles, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def bulk_assign_users(self, request, pk=None):
        """Bulk assign role to multiple users."""
        role = self.get_object()
        user_ids = request.data.get('user_ids', [])
        
        if not user_ids:
            return Response({
                'error': 'user_ids is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            assigned_count = self.role_service.bulk_assign_role(
                role, user_ids, request.user
            )
            
            return Response({
                'message': f'Role {role.name} assigned to {assigned_count} users',
                'assigned_count': assigned_count
            })
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def bulk_remove_users(self, request, pk=None):
        """Bulk remove role from multiple users."""
        role = self.get_object()
        user_ids = request.data.get('user_ids', [])
        
        if not user_ids:
            return Response({
                'error': 'user_ids is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            removed_count = self.role_service.bulk_remove_role(role, user_ids)
            
            return Response({
                'message': f'Role {role.name} removed from {removed_count} users',
                'removed_count': removed_count
            })
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
```

#### Role Permission Management Views
```python
# backend/tenants/views.py
class RolePermissionViewSet(viewsets.ViewSet):
    """
    ViewSet for managing role permissions.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.permission_service = PermissionService()
    
    @action(detail=True, methods=['get'])
    def permissions(self, request, pk=None):
        """Get role permissions."""
        try:
            role = TenantRole.objects.get(id=pk, tenant=request.user.tenant)
            permissions = role.permissions.all()
            
            serializer = RolePermissionSerializer(permissions, many=True)
            return Response(serializer.data)
        except TenantRole.DoesNotExist:
            return Response({
                'error': 'Role not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['post'])
    def assign_permission(self, request, pk=None):
        """Assign permission to role."""
        try:
            role = TenantRole.objects.get(id=pk, tenant=request.user.tenant)
            permission_name = request.data.get('permission_name')
            model_name = request.data.get('model_name')
            
            if not permission_name or not model_name:
                return Response({
                    'error': 'permission_name and model_name are required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get model class
            from django.apps import apps
            try:
                model_class = apps.get_model(model_name)
            except Exception:
                return Response({
                    'error': 'Invalid model name'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            permission = self.permission_service.assign_permission_to_role(
                role, permission_name, model_class
            )
            
            return Response({
                'message': f'Permission {permission_name} assigned to role {role.name}',
                'permission_id': permission.id
            })
        except TenantRole.DoesNotExist:
            return Response({
                'error': 'Role not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def remove_permission(self, request, pk=None):
        """Remove permission from role."""
        try:
            role = TenantRole.objects.get(id=pk, tenant=request.user.tenant)
            permission_name = request.data.get('permission_name')
            model_name = request.data.get('model_name')
            
            if not permission_name or not model_name:
                return Response({
                    'error': 'permission_name and model_name are required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get model class
            from django.apps import apps
            try:
                model_class = apps.get_model(model_name)
            except Exception:
                return Response({
                    'error': 'Invalid model name'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            result = self.permission_service.remove_permission_from_role(
                role, permission_name, model_class
            )
            
            if result:
                return Response({
                    'message': f'Permission {permission_name} removed from role {role.name}'
                })
            else:
                return Response({
                    'error': 'Permission not assigned to role'
                }, status=status.HTTP_400_BAD_REQUEST)
        except TenantRole.DoesNotExist:
            return Response({
                'error': 'Role not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
```

### 2. Role Management Serializers

#### Role Serializers
```python
# backend/tenants/serializers.py
from rest_framework import serializers
from django.contrib.auth.models import Permission
from .models import TenantRole, TenantUserRole, TenantUser

class TenantRoleSerializer(serializers.ModelSerializer):
    """Serializer for TenantRole model."""
    permissions_count = serializers.SerializerMethodField()
    users_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TenantRole
        fields = [
            'id', 'name', 'description', 'tenant', 'is_system_role',
            'created_at', 'updated_at', 'permissions_count', 'users_count'
        ]
        read_only_fields = ['id', 'tenant', 'created_at', 'updated_at']
    
    def get_permissions_count(self, obj):
        """Get count of permissions assigned to role."""
        return obj.permissions.count()
    
    def get_users_count(self, obj):
        """Get count of users assigned to role."""
        return obj.tenantuserrole_set.count()
    
    def validate_name(self, value):
        """Validate role name uniqueness within tenant."""
        tenant = self.context['request'].user.tenant
        if TenantRole.objects.filter(name=value, tenant=tenant).exists():
            raise serializers.ValidationError("Role with this name already exists")
        return value

class TenantUserRoleSerializer(serializers.ModelSerializer):
    """Serializer for TenantUserRole model."""
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    assigned_by_username = serializers.CharField(
        source='assigned_by.username', 
        read_only=True
    )
    
    class Meta:
        model = TenantUserRole
        fields = [
            'id', 'user', 'role', 'assigned_by', 'assigned_at',
            'user_username', 'user_email', 'role_name', 'assigned_by_username'
        ]
        read_only_fields = ['id', 'assigned_at']

class RolePermissionSerializer(serializers.ModelSerializer):
    """Serializer for role permissions."""
    content_type_app_label = serializers.CharField(
        source='content_type.app_label', 
        read_only=True
    )
    content_type_model = serializers.CharField(
        source='content_type.model', 
        read_only=True
    )
    
    class Meta:
        model = Permission
        fields = [
            'id', 'name', 'codename', 'content_type_app_label', 
            'content_type_model'
        ]

class UserRoleAssignmentSerializer(serializers.Serializer):
    """Serializer for user role assignment."""
    user_id = serializers.IntegerField()
    role_id = serializers.IntegerField()
    
    def validate_user_id(self, value):
        """Validate user exists and belongs to tenant."""
        tenant = self.context['request'].user.tenant
        if not TenantUser.objects.filter(id=value, tenant=tenant).exists():
            raise serializers.ValidationError("User not found")
        return value
    
    def validate_role_id(self, value):
        """Validate role exists and belongs to tenant."""
        tenant = self.context['request'].user.tenant
        if not TenantRole.objects.filter(id=value, tenant=tenant).exists():
            raise serializers.ValidationError("Role not found")
        return value

class BulkRoleAssignmentSerializer(serializers.Serializer):
    """Serializer for bulk role assignment."""
    user_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1
    )
    
    def validate_user_ids(self, value):
        """Validate all users exist and belong to tenant."""
        tenant = self.context['request'].user.tenant
        existing_users = TenantUser.objects.filter(
            id__in=value, 
            tenant=tenant
        ).values_list('id', flat=True)
        
        missing_users = set(value) - set(existing_users)
        if missing_users:
            raise serializers.ValidationError(
                f"Users not found: {missing_users}"
            )
        return value
```

### 3. Role Management Templates

#### Role List Template
```html
<!-- backend/templates/tenants/roles/list.html -->
{% extends 'base.html' %}
{% load static %}

{% block title %}Role Management{% endblock %}

{% block content %}
<div class="container mx-auto px-4 py-8">
    <div class="flex justify-between items-center mb-6">
        <h1 class="text-3xl font-bold text-gray-900">Role Management</h1>
        <button 
            class="bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded"
            onclick="openCreateRoleModal()"
        >
            Create Role
        </button>
    </div>

    <!-- Role List -->
    <div class="bg-white shadow overflow-hidden sm:rounded-md">
        <ul class="divide-y divide-gray-200">
            {% for role in roles %}
            <li class="px-6 py-4">
                <div class="flex items-center justify-between">
                    <div class="flex items-center">
                        <div class="flex-shrink-0">
                            <div class="h-10 w-10 rounded-full bg-gray-300 flex items-center justify-center">
                                <span class="text-sm font-medium text-gray-700">
                                    {{ role.name|first|upper }}
                                </span>
                            </div>
                        </div>
                        <div class="ml-4">
                            <div class="text-sm font-medium text-gray-900">
                                {{ role.name }}
                            </div>
                            <div class="text-sm text-gray-500">
                                {{ role.description }}
                            </div>
                            <div class="text-xs text-gray-400 mt-1">
                                {{ role.permissions.count }} permissions • 
                                {{ role.tenantuserrole_set.count }} users
                            </div>
                        </div>
                    </div>
                    <div class="flex space-x-2">
                        <button 
                            class="text-blue-600 hover:text-blue-900 text-sm font-medium"
                            onclick="editRole({{ role.id }})"
                        >
                            Edit
                        </button>
                        <button 
                            class="text-green-600 hover:text-green-900 text-sm font-medium"
                            onclick="managePermissions({{ role.id }})"
                        >
                            Permissions
                        </button>
                        <button 
                            class="text-purple-600 hover:text-purple-900 text-sm font-medium"
                            onclick="manageUsers({{ role.id }})"
                        >
                            Users
                        </button>
                        {% if not role.is_system_role %}
                        <button 
                            class="text-red-600 hover:text-red-900 text-sm font-medium"
                            onclick="deleteRole({{ role.id }})"
                        >
                            Delete
                        </button>
                        {% endif %}
                    </div>
                </div>
            </li>
            {% empty %}
            <li class="px-6 py-4 text-center text-gray-500">
                No roles found. Create your first role to get started.
            </li>
            {% endfor %}
        </ul>
    </div>
</div>

<!-- Create Role Modal -->
<div id="createRoleModal" class="fixed inset-0 bg-gray-600 bg-opacity-50 hidden">
    <div class="flex items-center justify-center min-h-screen">
        <div class="bg-white rounded-lg p-8 max-w-md w-full mx-4">
            <h3 class="text-lg font-medium text-gray-900 mb-4">Create New Role</h3>
            <form id="createRoleForm">
                <div class="mb-4">
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        Role Name
                    </label>
                    <input 
                        type="text" 
                        name="name" 
                        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        required
                    >
                </div>
                <div class="mb-4">
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        Description
                    </label>
                    <textarea 
                        name="description" 
                        rows="3"
                        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    ></textarea>
                </div>
                <div class="flex justify-end space-x-3">
                    <button 
                        type="button" 
                        class="px-4 py-2 text-gray-700 bg-gray-200 rounded-md hover:bg-gray-300"
                        onclick="closeCreateRoleModal()"
                    >
                        Cancel
                    </button>
                    <button 
                        type="submit" 
                        class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                    >
                        Create Role
                    </button>
                </div>
            </form>
        </div>
    </div>
</div>

<script>
function openCreateRoleModal() {
    document.getElementById('createRoleModal').classList.remove('hidden');
}

function closeCreateRoleModal() {
    document.getElementById('createRoleModal').classList.add('hidden');
}

function editRole(roleId) {
    window.location.href = `/admin/roles/${roleId}/edit/`;
}

function managePermissions(roleId) {
    window.location.href = `/admin/roles/${roleId}/permissions/`;
}

function manageUsers(roleId) {
    window.location.href = `/admin/roles/${roleId}/users/`;
}

function deleteRole(roleId) {
    if (confirm('Are you sure you want to delete this role?')) {
        fetch(`/api/roles/${roleId}/`, {
            method: 'DELETE',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json',
            },
        })
        .then(response => {
            if (response.ok) {
                window.location.reload();
            } else {
                alert('Error deleting role');
            }
        });
    }
}

document.getElementById('createRoleForm').addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const data = {
        name: formData.get('name'),
        description: formData.get('description')
    };
    
    fetch('/api/roles/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(data => {
        if (data.id) {
            window.location.reload();
        } else {
            alert('Error creating role');
        }
    });
});

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
</script>
{% endblock %}
```

#### Role Permission Management Template
```html
<!-- backend/templates/tenants/roles/permissions.html -->
{% extends 'base.html' %}
{% load static %}

{% block title %}Role Permissions - {{ role.name }}{% endblock %}

{% block content %}
<div class="container mx-auto px-4 py-8">
    <div class="mb-6">
        <a href="{% url 'role_list' %}" class="text-blue-600 hover:text-blue-900">
            ← Back to Roles
        </a>
        <h1 class="text-3xl font-bold text-gray-900 mt-2">
            Permissions for {{ role.name }}
        </h1>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- Current Permissions -->
        <div class="bg-white shadow rounded-lg p-6">
            <h2 class="text-xl font-semibold text-gray-900 mb-4">Current Permissions</h2>
            
            {% if role.permissions.all %}
            <div class="space-y-2">
                {% for permission in role.permissions.all %}
                <div class="flex items-center justify-between p-3 bg-gray-50 rounded-md">
                    <div>
                        <div class="font-medium text-gray-900">{{ permission.name }}</div>
                        <div class="text-sm text-gray-500">{{ permission.content_type.app_label }}.{{ permission.content_type.model }}</div>
                    </div>
                    <button 
                        class="text-red-600 hover:text-red-900 text-sm font-medium"
                        onclick="removePermission({{ role.id }}, '{{ permission.codename }}', '{{ permission.content_type.app_label }}.{{ permission.content_type.model }}')"
                    >
                        Remove
                    </button>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <p class="text-gray-500 text-center py-4">No permissions assigned to this role.</p>
            {% endif %}
        </div>

        <!-- Add Permissions -->
        <div class="bg-white shadow rounded-lg p-6">
            <h2 class="text-xl font-semibold text-gray-900 mb-4">Add Permissions</h2>
            
            <form id="addPermissionForm">
                <div class="mb-4">
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        Model
                    </label>
                    <select 
                        name="model_name" 
                        id="modelSelect"
                        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        required
                    >
                        <option value="">Select a model</option>
                        <option value="tenants.TenantUser">Tenant User</option>
                        <option value="tenants.TenantRole">Tenant Role</option>
                        <option value="app_main.Project">Project</option>
                        <option value="app_main.Task">Task</option>
                    </select>
                </div>
                
                <div class="mb-4">
                    <label class="block text-sm font-medium text-gray-700 mb-2">
                        Permission
                    </label>
                    <select 
                        name="permission_name" 
                        id="permissionSelect"
                        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        required
                    >
                        <option value="">Select a permission</option>
                        <option value="add">Add</option>
                        <option value="change">Change</option>
                        <option value="delete">Delete</option>
                        <option value="view">View</option>
                    </select>
                </div>
                
                <button 
                    type="submit" 
                    class="w-full px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                >
                    Add Permission
                </button>
            </form>
        </div>
    </div>
</div>

<script>
document.getElementById('addPermissionForm').addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const data = {
        permission_name: formData.get('permission_name'),
        model_name: formData.get('model_name')
    };
    
    fetch(`/api/roles/${roleId}/assign_permission/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'),
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(data => {
        if (data.message) {
            window.location.reload();
        } else {
            alert('Error adding permission');
        }
    });
});

function removePermission(roleId, permissionName, modelName) {
    if (confirm('Are you sure you want to remove this permission?')) {
        const data = {
            permission_name: permissionName,
            model_name: modelName
        };
        
        fetch(`/api/roles/${roleId}/remove_permission/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        })
        .then(response => response.json())
        .then(data => {
            if (data.message) {
                window.location.reload();
            } else {
                alert('Error removing permission');
            }
        });
    }
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
</script>
{% endblock %}
```

### 4. Role Management URLs

#### URL Configuration
```python
# backend/tenants/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TenantRoleViewSet, RolePermissionViewSet

router = DefaultRouter()
router.register(r'roles', TenantRoleViewSet, basename='role')
router.register(r'role-permissions', RolePermissionViewSet, basename='role-permission')

urlpatterns = [
    path('api/', include(router.urls)),
    path('admin/roles/', include([
        path('', TenantRoleViewSet.as_view({'get': 'list'}), name='role_list'),
        path('<int:pk>/', TenantRoleViewSet.as_view({'get': 'retrieve'}), name='role_detail'),
        path('<int:pk>/edit/', TenantRoleViewSet.as_view({'get': 'retrieve'}), name='role_edit'),
        path('<int:pk>/permissions/', RolePermissionViewSet.as_view({'get': 'permissions'}), name='role_permissions'),
        path('<int:pk>/users/', TenantRoleViewSet.as_view({'get': 'users'}), name='role_users'),
    ])),
]
```

### 5. Role Management Tests

#### Comprehensive Test Suite
```python
# backend/testing/tests/test_role_management.py
from django.test import TestCase, Client
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from tenants.models import TenantUser, TenantRole, Client
from tenants.services import PermissionService

class RoleManagementTests(APITestCase):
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
        self.client.force_authenticate(user=self.user)
    
    def test_create_role(self):
        """Test creating a new role."""
        url = reverse('role-list')
        data = {
            'name': 'New Role',
            'description': 'New role description'
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TenantRole.objects.count(), 2)
        self.assertEqual(TenantRole.objects.last().name, 'New Role')
    
    def test_update_role(self):
        """Test updating an existing role."""
        url = reverse('role-detail', args=[self.role.id])
        data = {
            'name': 'Updated Role',
            'description': 'Updated description'
        }
        
        response = self.client.put(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.role.refresh_from_db()
        self.assertEqual(self.role.name, 'Updated Role')
    
    def test_delete_role(self):
        """Test deleting a role."""
        url = reverse('role-detail', args=[self.role.id])
        
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(TenantRole.objects.count(), 0)
    
    def test_assign_user_to_role(self):
        """Test assigning a user to a role."""
        url = reverse('role-assign-user', args=[self.role.id])
        data = {'user_id': self.user.id}
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            self.user.tenantuserrole_set.filter(role=self.role).exists()
        )
    
    def test_remove_user_from_role(self):
        """Test removing a user from a role."""
        # First assign user to role
        self.user.tenantuserrole_set.create(role=self.role)
        
        url = reverse('role-remove-user', args=[self.role.id])
        data = {'user_id': self.user.id}
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(
            self.user.tenantuserrole_set.filter(role=self.role).exists()
        )
    
    def test_bulk_assign_users(self):
        """Test bulk assigning users to a role."""
        # Create additional users
        user2 = TenantUser.objects.create(
            username='user2',
            email='user2@example.com',
            tenant=self.tenant
        )
        user3 = TenantUser.objects.create(
            username='user3',
            email='user3@example.com',
            tenant=self.tenant
        )
        
        url = reverse('role-bulk-assign-users', args=[self.role.id])
        data = {'user_ids': [user2.id, user3.id]}
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.role.tenantuserrole_set.count(), 2
        )
    
    def test_get_role_users(self):
        """Test getting users assigned to a role."""
        # Assign user to role
        self.user.tenantuserrole_set.create(role=self.role)
        
        url = reverse('role-users', args=[self.role.id])
        
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['user'], self.user.id)

class RolePermissionTests(APITestCase):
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
        self.client.force_authenticate(user=self.user)
    
    def test_get_role_permissions(self):
        """Test getting permissions for a role."""
        url = reverse('role-permission-permissions', args=[self.role.id])
        
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)  # No permissions initially
    
    def test_assign_permission_to_role(self):
        """Test assigning a permission to a role."""
        url = reverse('role-permission-assign-permission', args=[self.role.id])
        data = {
            'permission_name': 'view_tenantuser',
            'model_name': 'tenants.TenantUser'
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.role.permissions.count(), 1)
    
    def test_remove_permission_from_role(self):
        """Test removing a permission from a role."""
        # First assign permission
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        
        content_type = ContentType.objects.get_for_model(TenantUser)
        permission = Permission.objects.get(
            codename='view_tenantuser',
            content_type=content_type
        )
        self.role.permissions.add(permission)
        
        url = reverse('role-permission-remove-permission', args=[self.role.id])
        data = {
            'permission_name': 'view_tenantuser',
            'model_name': 'tenants.TenantUser'
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.role.permissions.count(), 0)
```

### 6. Role Management Checklist

#### Implementation Checklist
- [ ] Role management views implemented
- [ ] Role serializers created
- [ ] Role management templates created
- [ ] URL configuration set up
- [ ] Comprehensive test suite
- [ ] Audit logging integrated
- [ ] Permission management integrated
- [ ] User assignment functionality
- [ ] Bulk operations implemented

#### Testing Checklist
- [ ] Unit tests for all views
- [ ] Integration tests for role operations
- [ ] Permission assignment tests
- [ ] User assignment tests
- [ ] Bulk operation tests
- [ ] Audit logging tests
- [ ] Security tests

#### UI Checklist
- [ ] Role list interface
- [ ] Role creation interface
- [ ] Role editing interface
- [ ] Permission management interface
- [ ] User assignment interface
- [ ] Responsive design
- [ ] Accessibility compliance

### 7. Next Steps

After completing role management interface:
1. Integrate with frontend components
2. Implement permission-based UI rendering
3. Add role-based navigation
4. Configure role-based form validation
5. Implement role-based API filtering
6. Add comprehensive monitoring

### References
- [Django REST Framework Viewsets](https://www.django-rest-framework.org/api-guide/viewsets/)
- [Django Serializers](https://www.django-rest-framework.org/api-guide/serializers/)
- [Django Templates](https://docs.djangoproject.com/en/stable/topics/templates/)
- [RBAC UI Patterns](https://en.wikipedia.org/wiki/Role-based_access_control) 