"""
Tenant-specific URL configuration for tenants app.

This file handles URLs for tenant-specific endpoints.
"""
from django.urls import path
from . import views

urlpatterns = [
    path('health/', views.health_check, name='tenant_health_check'),
    path('tenants/', views.tenant_list, name='tenant_list'),
    path('tenants/<int:tenant_id>/', views.tenant_detail, name='tenant_detail'),
] 