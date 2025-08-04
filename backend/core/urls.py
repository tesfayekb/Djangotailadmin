"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include

# Public URLs (shared tenant) - these are accessible without tenant context
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/public/', include('tenants.urls')),  # Public API endpoints
]

# Tenant-specific URLs (will be included by django-tenants)
def tenant_urls():
    return [
        path('api/', include('tenants.tenant_urls')),  # Tenant-specific API endpoints
    ]
