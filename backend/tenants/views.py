from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django_tenants.utils import tenant_context, schema_context
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Client, Domain, TenantUser
from .serializers import UserSerializer, TenantSerializer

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
