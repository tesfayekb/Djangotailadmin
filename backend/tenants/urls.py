from django.urls import path
from . import views

app_name = 'tenants'

urlpatterns = [
    path('health/', views.health_check, name='health_check'),
    path('tenants/', views.tenant_list, name='tenant_list'),
    path('tenants/<int:tenant_id>/', views.tenant_detail, name='tenant_detail'),
] 