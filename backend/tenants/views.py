from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django_tenants.utils import tenant_context, schema_context
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Client, Domain, TenantUser, TenantRole, TenantUserRole
from .serializers import (
    UserSerializer, TenantSerializer, TenantRoleSerializer, 
    TenantUserRoleSerializer, RolePermissionSerializer, UserRoleAssignmentSerializer
)
from .services import PermissionService
from .inheritance import PermissionInheritanceService

@csrf_exempt
@require_http_methods(["GET"])
def health_check(request):
    """Health check endpoint for API."""
    return JsonResponse({
        'status': 'healthy',
        'message': 'Tenant API is running'
    })

@csrf_exempt
@require_http_methods(["GET"])
def tenant_list(request):
    """List all tenants (public endpoint)."""
    # Use schema context to ensure we're in the shared schema
    with schema_context('public'):
        tenants = Client.objects.all()
        tenant_data = []
        
        for tenant in tenants:
            tenant_data.append({
                'id': tenant.id,
                'name': tenant.name,
                'paid_until': tenant.paid_until.isoformat() if tenant.paid_until else None,
                'on_trial': tenant.on_trial,
                'created_on': tenant.created_on.isoformat() if tenant.created_on else None,
            })
        
        return JsonResponse({
            'tenants': tenant_data,
            'count': len(tenant_data)
        })

@csrf_exempt
@require_http_methods(["GET"])
def tenant_detail(request, tenant_id):
    """Get specific tenant details (public endpoint)."""
    # Use schema context to ensure we're in the shared schema
    with schema_context('public'):
        try:
            tenant = Client.objects.get(id=tenant_id)
            domains = Domain.objects.filter(tenant=tenant)
            
            domain_data = []
            for domain in domains:
                domain_data.append({
                    'domain': domain.domain,
                    'is_primary': domain.is_primary,
                })
            
            return JsonResponse({
                'id': tenant.id,
                'name': tenant.name,
                'paid_until': tenant.paid_until.isoformat() if tenant.paid_until else None,
                'on_trial': tenant.on_trial,
                'created_on': tenant.created_on.isoformat() if tenant.created_on else None,
                'domains': domain_data
            })
        except Client.DoesNotExist:
            return JsonResponse({
                'error': 'Tenant not found'
            }, status=404)


class UserViewSet(viewsets.ModelViewSet):
    """User ViewSet for tenant-specific user management"""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Filter users by current tenant"""
        if hasattr(self.request, 'tenant'):
            return TenantUser.objects.filter(tenant=self.request.tenant)
        return TenantUser.objects.none()
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Get current user information"""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a user"""
        user = self.get_object()
        user.is_active = True
        user.save()
        return Response({'message': 'User activated successfully'})
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate a user"""
        user = self.get_object()
        user.is_active = False
        user.save()
        return Response({'message': 'User deactivated successfully'})


class TenantViewSet(viewsets.ModelViewSet):
    """Tenant ViewSet for tenant management"""
    serializer_class = TenantSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Filter tenants based on user permissions"""
        if hasattr(self.request, 'tenant'):
            # For tenant users, only show their own tenant
            return Client.objects.filter(id=self.request.tenant.id)
        else:
            # For superadmin, show all tenants
            return Client.objects.all()
    
    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current tenant information"""
        if hasattr(request, 'tenant'):
            serializer = self.get_serializer(request.tenant)
            return Response(serializer.data)
        return Response({'error': 'No tenant found'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['post'])
    def extend_trial(self, request, pk=None):
        """Extend trial period for a tenant"""
        tenant = self.get_object()
        # Add 30 days to trial
        from django.utils import timezone
        from datetime import timedelta
        tenant.paid_until = timezone.now().date() + timedelta(days=30)
        tenant.on_trial = True
        tenant.save()
        return Response({'message': 'Trial extended successfully'})


# RBAC Views

class TenantRoleViewSet(viewsets.ModelViewSet):
    """Tenant role management ViewSet"""
    queryset = TenantRole.objects.all()
    serializer_class = TenantRoleSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Filter roles by tenant."""
        return TenantRole.objects.filter(tenant=self.request.user.tenant)
    
    def perform_create(self, serializer):
        """Set tenant when creating role."""
        serializer.save(tenant=self.request.user.tenant)
    
    @action(detail=True, methods=['post'])
    def assign_user(self, request, pk=None):
        """Assign role to user."""
        role = self.get_object()
        serializer = UserRoleAssignmentSerializer(data=request.data, context={'request': request})
        
        if serializer.is_valid():
            user = serializer.validated_data['user']
            role = serializer.validated_data['role']
            
            permission_service = PermissionService()
            user_role = permission_service.assign_role_to_user(
                user, role, request.user
            )
            
            return Response({
                'message': f'Role {role.name} assigned to {user.username}',
                'user_role_id': user_role.id
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def remove_user(self, request, pk=None):
        """Remove role from user."""
        role = self.get_object()
        user_id = request.data.get('user_id')
        
        try:
            user = TenantUser.objects.get(id=user_id, tenant=request.user.tenant)
            permission_service = PermissionService()
            success = permission_service.remove_role_from_user(user, role)
            
            if success:
                return Response({
                    'message': f'Role {role.name} removed from {user.username}'
                })
            else:
                return Response({
                    'error': 'User does not have this role'
                }, status=status.HTTP_400_BAD_REQUEST)
        except TenantUser.DoesNotExist:
            return Response({
                'error': 'User not found'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def assign_permissions(self, request, pk=None):
        """Assign permissions to role."""
        role = self.get_object()
        serializer = RolePermissionSerializer(data=request.data)
        
        if serializer.is_valid():
            permission_ids = serializer.validated_data['permissions']
            from django.contrib.auth.models import Permission
            
            permissions = Permission.objects.filter(id__in=permission_ids)
            role.permissions.set(permissions)
            
            return Response({
                'message': f'{permissions.count()} permissions assigned to role {role.name}'
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'])
    def permissions(self, request, pk=None):
        """Get permissions for a role."""
        role = self.get_object()
        permissions = role.permissions.all()
        
        permission_data = []
        for permission in permissions:
            permission_data.append({
                'id': permission.id,
                'name': permission.name,
                'codename': permission.codename,
                'content_type': f"{permission.content_type.app_label}.{permission.content_type.model}"
            })
        
        return Response({
            'role': role.name,
            'permissions': permission_data,
            'count': len(permission_data)
        })
    
    @action(detail=True, methods=['get'])
    def users(self, request, pk=None):
        """Get users assigned to a role."""
        role = self.get_object()
        user_roles = TenantUserRole.objects.filter(role=role).select_related('user')
        
        users_data = []
        for user_role in user_roles:
            users_data.append({
                'id': user_role.user.id,
                'username': user_role.user.username,
                'email': user_role.user.email,
                'assigned_at': user_role.created_at.isoformat(),
                'assigned_by': user_role.assigned_by.username if user_role.assigned_by else None
            })
        
        return Response({
            'role': role.name,
            'users': users_data,
            'count': len(users_data)
        })


class TenantUserRoleViewSet(viewsets.ModelViewSet):
    """Tenant user role assignment ViewSet"""
    queryset = TenantUserRole.objects.all()
    serializer_class = TenantUserRoleSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Filter user roles by tenant."""
        return TenantUserRole.objects.filter(
            user__tenant=self.request.user.tenant
        ).select_related('user', 'role', 'assigned_by')
    
    def perform_create(self, serializer):
        """Set assigned_by when creating user role."""
        serializer.save(assigned_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def my_roles(self, request):
        """Get current user's roles."""
        user_roles = TenantUserRole.objects.filter(
            user=request.user
        ).select_related('role')
        
        roles_data = []
        for user_role in user_roles:
            roles_data.append({
                'id': user_role.role.id,
                'name': user_role.role.name,
                'description': user_role.role.description,
                'is_system_role': user_role.role.is_system_role,
                'assigned_at': user_role.created_at.isoformat(),
                'assigned_by': user_role.assigned_by.username if user_role.assigned_by else None
            })
        
        return Response({
            'user': request.user.username,
            'roles': roles_data,
            'count': len(roles_data)
        })
    
    @action(detail=False, methods=['get'])
    def my_permissions(self, request):
        """Get current user's permissions."""
        permission_service = PermissionService()
        permissions = permission_service.get_user_permissions(request.user)
        
        permission_data = []
        for permission in permissions:
            permission_data.append({
                'id': permission.id,
                'name': permission.name,
                'codename': permission.codename,
                'content_type': f"{permission.content_type.app_label}.{permission.content_type.model}"
            })
        
        return Response({
            'user': request.user.username,
            'permissions': permission_data,
            'count': len(permission_data)
        })


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    """Permission ViewSet for listing available permissions"""
    permission_classes = [permissions.IsAuthenticated]
    
    def list(self, request):
        """List all available permissions."""
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        
        permissions = Permission.objects.select_related('content_type').all()
        
        permission_data = []
        for permission in permissions:
            permission_data.append({
                'id': permission.id,
                'name': permission.name,
                'codename': permission.codename,
                'content_type': f"{permission.content_type.app_label}.{permission.content_type.model}",
                'content_type_id': permission.content_type.id
            })
        
        return Response({
            'permissions': permission_data,
            'count': len(permission_data)
        })
    
    @action(detail=False, methods=['get'])
    def by_content_type(self, request):
        """Get permissions grouped by content type."""
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        
        content_type_id = request.query_params.get('content_type_id')
        if content_type_id:
            permissions = Permission.objects.filter(content_type_id=content_type_id)
        else:
            permissions = Permission.objects.select_related('content_type').all()
        
        # Group by content type
        grouped_permissions = {}
        for permission in permissions:
            content_type_name = f"{permission.content_type.app_label}.{permission.content_type.model}"
            if content_type_name not in grouped_permissions:
                grouped_permissions[content_type_name] = []
            
            grouped_permissions[content_type_name].append({
                'id': permission.id,
                'name': permission.name,
                'codename': permission.codename
            })
        
        return Response({
            'grouped_permissions': grouped_permissions
        })
