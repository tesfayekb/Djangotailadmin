from django.contrib import admin
from django_tenants.admin import TenantAdminMixin
from .models import Client, Domain, TenantUser, TenantRole, TenantPermission

@admin.register(Client)
class ClientAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'paid_until', 'on_trial', 'created_on')
    list_filter = ('on_trial', 'created_on')
    search_fields = ('name',)
    readonly_fields = ('created_on',)

@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ('domain', 'tenant', 'is_primary')
    list_filter = ('is_primary',)
    search_fields = ('domain', 'tenant__name')
    autocomplete_fields = ['tenant']

@admin.register(TenantUser)
class TenantUserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'tenant', 'is_tenant_admin', 'is_active')
    list_filter = ('is_tenant_admin', 'is_active', 'tenant')
    search_fields = ('username', 'email', 'tenant__name')
    autocomplete_fields = ['tenant']
    readonly_fields = ('date_joined', 'last_login')

@admin.register(TenantRole)
class TenantRoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'tenant', 'description')
    list_filter = ('tenant',)
    search_fields = ('name', 'tenant__name', 'description')
    autocomplete_fields = ['tenant', 'permissions']
    filter_horizontal = ['permissions']

@admin.register(TenantPermission)
class TenantPermissionAdmin(admin.ModelAdmin):
    list_display = ('name', 'codename', 'tenant')
    list_filter = ('tenant',)
    search_fields = ('name', 'codename', 'tenant__name')
    autocomplete_fields = ['tenant']
