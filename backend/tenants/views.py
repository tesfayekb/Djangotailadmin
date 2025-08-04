from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django_tenants.utils import tenant_context, schema_context
from .models import Client, Domain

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
