# Horizontal Sharding Implementation
## Complete Guide to Horizontal Database Sharding

### Overview

This document provides the complete implementation guide for horizontal database sharding in the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `DATABASE_SHARDING_OVERVIEW.md` - Database sharding overview
- `VERTICAL_SHARDING.md` - Vertical sharding implementation
- `SHARD_ROUTING.md` - Shard routing implementation
- `DATABASE_MIGRATION_STRATEGIES.md` - Database migration strategies

### **Horizontal Sharding Strategy**

#### **Sharding Key Selection**
**Primary Strategy:** Use tenant ID as the sharding key
- [ ] Implement consistent hashing for tenant distribution
- [ ] Set up shard mapping table
- [ ] Configure automatic shard assignment
- [ ] Implement shard rebalancing

**Sharding Key Implementation:**
```python
# backend/tenants/sharding.py
import hashlib
from django.conf import settings

class ShardRouter:
    def __init__(self):
        self.shard_count = getattr(settings, 'SHARD_COUNT', 4)
        self.shard_mapping = {}
    
    def get_shard_for_tenant(self, tenant_id):
        """Get the appropriate shard for a tenant."""
        hash_value = hashlib.md5(str(tenant_id).encode()).hexdigest()
        shard_index = int(hash_value[:8], 16) % self.shard_count
        return f'shard_{shard_index}'
    
    def get_database_for_tenant(self, tenant_id):
        """Get the database name for a tenant."""
        shard = self.get_shard_for_tenant(tenant_id)
        return f'saas_{shard}'
```

#### **Shard Configuration**
**Database Settings:**
```python
# backend/core/settings/sharding.py
SHARD_COUNT = 4
SHARD_DATABASES = {
    'shard_0': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': 'saas_shard_0',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    },
    'shard_1': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': 'saas_shard_1',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    },
    'shard_2': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': 'saas_shard_2',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    },
    'shard_3': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': 'saas_shard_3',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    },
}
```

#### **Shard Routing Middleware**
**Database Router:**
```python
# backend/tenants/routers.py
from django.conf import settings
from .sharding import ShardRouter

class TenantRouter:
    def __init__(self):
        self.shard_router = ShardRouter()
    
    def db_for_read(self, model, **hints):
        """Route read operations to appropriate shard."""
        if hasattr(model, '_meta') and hasattr(model._meta, 'app_label'):
            if model._meta.app_label == 'tenants':
                tenant = getattr(settings, 'CURRENT_TENANT', None)
                if tenant:
                    return self.shard_router.get_database_for_tenant(tenant.id)
        return 'default'
    
    def db_for_write(self, model, **hints):
        """Route write operations to appropriate shard."""
        if hasattr(model, '_meta') and hasattr(model._meta, 'app_label'):
            if model._meta.app_label == 'tenants':
                tenant = getattr(settings, 'CURRENT_TENANT', None)
                if tenant:
                    return self.shard_router.get_database_for_tenant(tenant.id)
        return 'default'
    
    def allow_relation(self, obj1, obj2, **hints):
        """Allow relations between objects in the same shard."""
        return True
    
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """Allow migrations on all shards."""
        return True
```

### **Implementation Requirements**

#### **Technical Requirements**
- [ ] Shard routing middleware implemented
- [ ] Cross-shard query optimization
- [ ] Shard failover mechanisms
- [ ] Data consistency across shards
- [ ] Backup and recovery per shard
- [ ] Monitoring and alerting

#### **Performance Requirements**
- [ ] Query response time under 200ms
- [ ] Cross-shard query optimization
- [ ] Efficient shard routing
- [ ] Minimal data transfer between shards

#### **Operational Requirements**
- [ ] Automated shard management
- [ ] Shard health monitoring
- [ ] Automated failover procedures
- [ ] Shard scaling capabilities

### **Testing Strategy**

#### **Unit Tests**
```python
# backend/testing/tests/test_horizontal_sharding.py
from django.test import TestCase
from tenants.sharding import ShardRouter
from tenants.models import Client

class HorizontalShardingTests(TestCase):
    def setUp(self):
        self.shard_router = ShardRouter()
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
    
    def test_shard_assignment(self):
        """Test that tenants are assigned to shards correctly."""
        shard = self.shard_router.get_shard_for_tenant(self.tenant.id)
        self.assertIsNotNone(shard)
        self.assertTrue(shard.startswith('shard_'))
    
    def test_database_assignment(self):
        """Test that database names are assigned correctly."""
        db_name = self.shard_router.get_database_for_tenant(self.tenant.id)
        self.assertIsNotNone(db_name)
        self.assertTrue(db_name.startswith('saas_'))
    
    def test_consistent_sharding(self):
        """Test that same tenant always gets same shard."""
        shard1 = self.shard_router.get_shard_for_tenant(self.tenant.id)
        shard2 = self.shard_router.get_shard_for_tenant(self.tenant.id)
        self.assertEqual(shard1, shard2)
```

#### **Integration Tests**
```python
# backend/testing/tests/test_shard_routing.py
from django.test import TestCase
from django.db import connections
from tenants.models import TenantUser
from tenants.routers import TenantRouter

class ShardRoutingTests(TestCase):
    def setUp(self):
        self.router = TenantRouter()
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
    
    def test_read_routing(self):
        """Test that read operations are routed correctly."""
        db = self.router.db_for_read(TenantUser)
        self.assertIsNotNone(db)
    
    def test_write_routing(self):
        """Test that write operations are routed correctly."""
        db = self.router.db_for_write(TenantUser)
        self.assertIsNotNone(db)
```

#### **Performance Tests**
```python
# backend/testing/tests/test_shard_performance.py
import time
from django.test import TestCase
from tenants.models import TenantUser

class ShardPerformanceTests(TestCase):
    def test_shard_query_performance(self):
        """Test that shard queries perform within requirements."""
        start_time = time.time()
        
        # Perform a query
        users = TenantUser.objects.all()
        list(users)  # Force evaluation
        
        query_time = time.time() - start_time
        self.assertLess(query_time, 0.2)  # Under 200ms
```

### **Success Criteria**

#### **Technical Requirements**
- [ ] Horizontal sharding implemented
- [ ] Shard routing working correctly
- [ ] Cross-shard queries optimized
- [ ] Failover mechanisms active
- [ ] Monitoring systems configured

#### **Performance Requirements**
- [ ] All queries under 200ms response time
- [ ] Cross-shard queries optimized
- [ ] Efficient shard routing
- [ ] Minimal data transfer overhead

#### **Operational Requirements**
- [ ] Automated shard management
- [ ] Health monitoring active
- [ ] Failover procedures tested
- [ ] Scaling capabilities verified

### **Next Steps**

After implementing horizontal sharding, proceed to:
1. **Vertical Sharding** - Split database by functionality
2. **Shard Routing** - Advanced routing strategies
3. **Cross-Shard Queries** - Optimize multi-shard operations
4. **Shard Monitoring** - Health and performance monitoring

### **Cross-Reference Documentation**

This document references and is referenced by:
- `DATABASE_SHARDING_OVERVIEW.md` - Database sharding overview
- `VERTICAL_SHARDING.md` - Vertical sharding implementation
- `SHARD_ROUTING.md` - Shard routing implementation
- `DATABASE_MIGRATION_STRATEGIES.md` - Migration strategies
- `PHASE_8_REVIEW_ENHANCEMENT.md` - Production configuration 