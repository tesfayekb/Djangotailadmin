"""
Tenant-specific URL configuration for tenants app.

This file handles URLs for tenant-specific endpoints.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .auth_views import (
    CustomAuthToken, UserRegistrationView, UserLoginView, UserLogoutView,
    UserProfileView, PasswordChangeView, PasswordResetView, 
    PasswordResetConfirmView, user_info, check_email, check_username
)

# API Router
router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'tenants', views.TenantViewSet, basename='tenant')
router.register(r'roles', views.TenantRoleViewSet, basename='role')
router.register(r'user-roles', views.TenantUserRoleViewSet, basename='user-role')
router.register(r'permissions', views.PermissionViewSet, basename='permission')

urlpatterns = [
    # Health check
    path('health/', views.health_check, name='tenant_health_check'),
    
    # Authentication endpoints
    path('api/auth/token/', CustomAuthToken.as_view(), name='auth_token'),
    path('api/auth/register/', UserRegistrationView.as_view(), name='user_register'),
    path('api/auth/login/', UserLoginView.as_view(), name='user_login'),
    path('api/auth/logout/', UserLogoutView.as_view(), name='user_logout'),
    path('api/auth/profile/', UserProfileView.as_view(), name='user_profile'),
    path('api/auth/password/change/', PasswordChangeView.as_view(), name='password_change'),
    path('api/auth/password/reset/', PasswordResetView.as_view(), name='password_reset'),
    path('api/auth/password/reset/confirm/', PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('api/auth/user-info/', user_info, name='user_info'),
    path('api/auth/check-email/', check_email, name='check_email'),
    path('api/auth/check-username/', check_username, name='check_username'),
    
    # API endpoints
    path('api/', include(router.urls)),
    
    # Legacy endpoints
    path('tenants/', views.tenant_list, name='tenant_list'),
    path('tenants/<int:tenant_id>/', views.tenant_detail, name='tenant_detail'),
] 