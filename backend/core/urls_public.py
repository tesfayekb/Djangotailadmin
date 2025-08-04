"""
Public schema URL configuration for core project.

This file handles URLs for the public schema (shared tenant).
"""
from django.contrib import admin
from django.urls import path, include

# Public URLs (shared tenant) - these are accessible without tenant context
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/public/', include('tenants.urls')),  # Public API endpoints
] 