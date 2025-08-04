from django.urls import path
from . import views

app_name = 'tenant'

urlpatterns = [
    # Tenant-specific API endpoints
    path('api/health/', views.health_check, name='health_check'),
    path('api/tenants/', views.tenant_list, name='tenant_list'),
    path('api/tenants/<int:tenant_id>/', views.tenant_detail, name='tenant_detail'),
] 