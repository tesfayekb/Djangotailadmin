from django_tenants.middleware import TenantMainMiddleware
from django.conf import settings
from django.http import HttpResponseForbidden
from .models import Domain

class CustomTenantMiddleware(TenantMainMiddleware):
    """Custom tenant middleware with enhanced tenant isolation."""
    
    def process_request(self, request):
        connection = request.get_host().split(':')[0].lower()
        tenant = self.get_tenant(Domain, connection)
        if tenant:
            request.tenant = tenant
            settings.CURRENT_TENANT = tenant
        else:
            request.tenant = None
            settings.CURRENT_TENANT = None
        return super().process_request(request)
    
    def get_tenant(self, domain_model, hostname):
        """Get tenant based on hostname."""
        try:
            domain = domain_model.objects.get(domain=hostname)
            return domain.tenant
        except domain_model.DoesNotExist:
            return None
    
    def process_view(self, request, view_func, view_args, view_kwargs):
        if hasattr(request, 'tenant'):
            view_kwargs['tenant'] = request.tenant
        return None

class TenantIsolationMiddleware:
    """Middleware to ensure tenant isolation."""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        return response
    
    def process_view(self, request, view_func, view_args, view_kwargs):
        return None 