from django.db import models
from django.contrib.auth.models import AbstractUser
from core.models import BaseModel

class Client(BaseModel):
    """Tenant client model for multi-tenancy."""
    name = models.CharField(max_length=100)
    paid_until = models.DateField()
    on_trial = models.BooleanField(default=True)
    created_on = models.DateField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Domain(BaseModel):
    """Domain model for tenant domains."""
    domain = models.CharField(max_length=253, unique=True)
    is_primary = models.BooleanField(default=True)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='domains')
    
    def __str__(self):
        return self.domain

class TenantUser(AbstractUser, BaseModel):
    """Custom user model for tenant users."""
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='users')
    is_tenant_admin = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('username', 'tenant')
    
    def save(self, *args, **kwargs):
        if not self.pk and hasattr(self, 'tenant'):
            self.username = f"{self.username}@{self.tenant.id}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.username}@{self.tenant.name}"

class TenantRole(BaseModel):
    """Role model for tenant-specific roles."""
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='roles')
    permissions = models.ManyToManyField('TenantPermission', blank=True)
    
    class Meta:
        unique_together = ('name', 'tenant')
    
    def __str__(self):
        return f"{self.name} ({self.tenant.name})"

class TenantPermission(BaseModel):
    """Permission model for tenant-specific permissions."""
    name = models.CharField(max_length=100)
    codename = models.CharField(max_length=100)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='permissions')
    
    class Meta:
        unique_together = ('codename', 'tenant')
    
    def __str__(self):
        return f"{self.name} ({self.tenant.name})"
