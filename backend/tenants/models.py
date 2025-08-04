from django.db import models
from django_tenants.models import TenantMixin, DomainMixin
from django.contrib.auth.models import AbstractUser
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
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='users', null=True, blank=True)
    is_tenant_admin = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('username', 'tenant')
    
    def save(self, *args, **kwargs):
        if not self.pk and hasattr(self, 'tenant') and self.tenant:
            self.username = f"{self.username}@{self.tenant.id}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        if self.tenant:
            return f"{self.username}@{self.tenant.name}"
        return self.username

class TenantRole(BaseModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='roles')
    permissions = models.ManyToManyField('TenantPermission', blank=True)
    
    class Meta:
        unique_together = ('name', 'tenant')
    
    def __str__(self):
        return f"{self.name} ({self.tenant.name})"

class TenantPermission(BaseModel):
    name = models.CharField(max_length=100)
    codename = models.CharField(max_length=100)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='permissions')
    
    class Meta:
        unique_together = ('codename', 'tenant')
    
    def __str__(self):
        return f"{self.name} ({self.tenant.name})"
