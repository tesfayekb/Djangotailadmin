from django.db import models
from django_tenants.models import TenantMixin, DomainMixin
from django.contrib.auth.models import AbstractUser, Permission
from django.contrib.contenttypes.models import ContentType
from core.models import BaseModel

class Client(TenantMixin):
    name = models.CharField(max_length=100)
    paid_until = models.DateField()
    on_trial = models.BooleanField(default=True)
    created_on = models.DateField(auto_now_add=True)
    
    auto_create_schema = True
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.schema_name:
            # Generate a valid schema name from the tenant name
            self.schema_name = self.name.lower().replace(' ', '_').replace('-', '_')
        super().save(*args, **kwargs)

class Domain(DomainMixin):
    pass

class TenantUser(AbstractUser, BaseModel):
    tenant_id = models.IntegerField(null=True, blank=True)  # Store tenant ID instead of ForeignKey
    is_tenant_admin = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('username', 'tenant_id')
    
    def save(self, *args, **kwargs):
        if not self.pk and hasattr(self, 'tenant_id') and self.tenant_id:
            self.username = f"{self.username}@{self.tenant_id}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        if self.tenant_id:
            return f"{self.username}@{self.tenant_id}"
        return self.username
    
    @property
    def tenant(self):
        """Get the tenant object from the public schema."""
        from django_tenants.utils import schema_context
        with schema_context('public'):
            from tenants.models import Client
            try:
                return Client.objects.get(id=self.tenant_id)
            except Client.DoesNotExist:
                return None

class TenantRole(BaseModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    tenant_id = models.IntegerField(default=1)  # Store tenant ID instead of ForeignKey
    permissions = models.ManyToManyField(Permission, blank=True)
    is_system_role = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('name', 'tenant_id')
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} (Tenant ID: {self.tenant_id})"
    
    @property
    def tenant(self):
        """Get the tenant object from the public schema."""
        from django_tenants.utils import schema_context
        with schema_context('public'):
            from tenants.models import Client
            try:
                return Client.objects.get(id=self.tenant_id)
            except Client.DoesNotExist:
                return None

class TenantUserRole(BaseModel):
    user = models.ForeignKey(TenantUser, on_delete=models.CASCADE)
    role = models.ForeignKey(TenantRole, on_delete=models.CASCADE)
    assigned_by = models.ForeignKey(TenantUser, on_delete=models.SET_NULL, null=True, related_name='role_assignments')
    
    class Meta:
        unique_together = ('user', 'role')
    
    def __str__(self):
        return f"{self.user.username} - {self.role.name}"
    
    def clean(self):
        """Validate that user and role belong to the same tenant."""
        from django.core.exceptions import ValidationError
        
        if self.user and self.role:
            if self.user.tenant_id != self.role.tenant_id:
                raise ValidationError(
                    f"Cannot assign role '{self.role.name}' (tenant {self.role.tenant_id}) "
                    f"to user '{self.user.username}' (tenant {self.user.tenant_id}). "
                    "Users can only be assigned roles from their own tenant."
                )
    
    def save(self, *args, **kwargs):
        """Validate before saving."""
        self.clean()
        super().save(*args, **kwargs)
