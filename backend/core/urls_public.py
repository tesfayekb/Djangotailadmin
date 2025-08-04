"""
Public schema URL configuration for core project.

This file handles URLs for the public schema (shared tenant).
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from tenants.auth_views import (
    CustomAuthToken, UserRegistrationView, UserLoginView, UserLogoutView,
    UserProfileView, PasswordChangeView, PasswordResetView, 
    PasswordResetConfirmView, user_info, check_email, check_username
)

# Public URLs (shared tenant) - these are accessible without tenant context
urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Public authentication endpoints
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
    
    # Public API endpoints
    path('api/public/', include('tenants.urls')),
] 