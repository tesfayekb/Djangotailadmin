from django.contrib import admin
from django_tenants.admin import TenantAdminMixin
from .models import Client, Domain, TenantUser, TenantRole, TenantUserRole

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
    list_display = ('name', 'tenant_id', 'description', 'is_system_role')
    list_filter = ('is_system_role',)
    search_fields = ('name', 'description')
    filter_horizontal = ['permissions']

@admin.register(TenantUserRole)
class TenantUserRoleAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'assigned_by', 'created_at')
    list_filter = ('role',)
    search_fields = ('user__username', 'role__name', 'assigned_by__username')
    autocomplete_fields = ['user', 'role', 'assigned_by']
    readonly_fields = ('created_at',)
