# Shard Routing Implementation
## Complete Guide to Database Shard Routing

### Overview

This document provides the complete implementation guide for shard routing in the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `DATABASE_SHARDING_OVERVIEW.md` - Database sharding overview
- `HORIZONTAL_SHARDING.md` - Horizontal sharding implementation
- `VERTICAL_SHARDING.md` - Vertical sharding implementation
- `MIGRATION_STRATEGIES.md` - Database migration strategies

### **Shard Routing Strategy**

#### **Router Configuration**
**Purpose:** Route database operations to appropriate shards
- [ ] Implement database router for shard selection
- [ ] Configure shard mapping table
- [ ] Set up cross-shard query handling
- [ ] Implement shard failover mechanisms

**Database Router:**
```python
# backend/core/routers.py
from django.conf import settings
from tenants.models import Client

class ShardRouter:
    def __init__(self):
        self.shard_mapping = {}
        self._load_shard_mapping()
    
    def _load_shard_mapping(self):
        """Load shard mapping from database or configuration."""
        # This would typically load from a configuration table
        self.shard_mapping = {
            'tenant_1': 'shard_0',
            'tenant_2': 'shard_1',
            'tenant_3': 'shard_2',
            'tenant_4': 'shard_3',
        }
    
    def get_shard_for_tenant(self, tenant_id):
        """Get the appropriate shard for a tenant."""
        tenant_key = f'tenant_{tenant_id}'
        return self.shard_mapping.get(tenant_key, 'default')
    
    def db_for_read(self, model, **hints):
        """Route read operations to appropriate shard."""
        if hasattr(model, '_meta') and hasattr(model._meta, 'app_label'):
            if model._meta.app_label == 'tenants':
                tenant = getattr(settings, 'CURRENT_TENANT', None)
                if tenant:
                    return self.get_shard_for_tenant(tenant.id)
        return 'default'
    
    def db_for_write(self, model, **hints):
        """Route write operations to appropriate shard."""
        if hasattr(model, '_meta') and hasattr(model._meta, 'app_label'):
            if model._meta.app_label == 'tenants':
                tenant = getattr(settings, 'CURRENT_TENANT', None)
                if tenant:
                    return self.get_shard_for_tenant(tenant.id)
        return 'default'
    
    def allow_relation(self, obj1, obj2, **hints):
        """Allow relations between objects in the same shard."""
        return True
    
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """Allow migrations on all shards."""
        return True
```

#### **Cross-Shard Query Handling**
**Cross-Shard Query Service:**
```python
# backend/tenants/services.py
from django.db import connections
from django.conf import settings

class CrossShardQueryService:
    def __init__(self):
        self.connections = connections
    
    def execute_cross_shard_query(self, query, params=None):
        """Execute a query across multiple shards."""
        results = []
        
        for shard_name in self.get_active_shards():
            with self.connections[shard_name].cursor() as cursor:
                cursor.execute(query, params or [])
                shard_results = cursor.fetchall()
                results.extend(shard_results)
        
        return results
    
    def get_active_shards(self):
        """Get list of active shards."""
        return ['shard_0', 'shard_1', 'shard_2', 'shard_3']
    
    def aggregate_cross_shard_data(self, aggregation_query):
        """Aggregate data across multiple shards."""
        aggregated_data = {}
        
        for shard_name in self.get_active_shards():
            with self.connections[shard_name].cursor() as cursor:
                cursor.execute(aggregation_query)
                shard_data = cursor.fetchone()
                
                # Merge data from different shards
                for key, value in shard_data.items():
                    if key in aggregated_data:
                        aggregated_data[key] += value
                    else:
                        aggregated_data[key] = value
        
        return aggregated_data
```

#### **Shard Health Monitoring**
**Shard Health Check Service:**
```python
# backend/tenants/health.py
import time
from django.db import connections
from django.conf import settings

class ShardHealthService:
    def __init__(self):
        self.connections = connections
    
    def check_shard_health(self, shard_name):
        """Check health of a specific shard."""
        try:
            with self.connections[shard_name].cursor() as cursor:
                start_time = time.time()
                cursor.execute("SELECT 1")
                response_time = time.time() - start_time
                
                return {
                    'shard': shard_name,
                    'status': 'healthy',
                    'response_time': response_time,
                    'last_check': time.time()
                }
        except Exception as e:
            return {
                'shard': shard_name,
                'status': 'unhealthy',
                'error': str(e),
                'last_check': time.time()
            }
    
    def check_all_shards(self):
        """Check health of all shards."""
        health_status = {}
        
        for shard_name in self.get_shard_names():
            health_status[shard_name] = self.check_shard_health(shard_name)
        
        return health_status
    
    def get_shard_names(self):
        """Get list of all shard names."""
        return ['shard_0', 'shard_1', 'shard_2', 'shard_3']
    
    def get_unhealthy_shards(self):
        """Get list of unhealthy shards."""
        health_status = self.check_all_shards()
        return [
            shard_name for shard_name, status in health_status.items()
            if status['status'] == 'unhealthy'
        ]
```

### **Implementation Requirements**

#### **Technical Requirements**
- [ ] Shard router implementation
- [ ] Cross-shard query handling
- [ ] Shard health monitoring
- [ ] Failover mechanisms
- [ ] Load balancing across shards
- [ ] Performance optimization

#### **Performance Requirements**
- [ ] Query routing response time under 10ms
- [ ] Cross-shard query optimization
- [ ] Efficient shard selection
- [ ] Minimal routing overhead

#### **Operational Requirements**
- [ ] Automated shard management
- [ ] Health monitoring active
- [ ] Automated failover procedures
- [ ] Performance monitoring configured

### **Testing Strategy**

#### **Unit Tests**
```python
# backend/testing/tests/test_shard_routing.py
from django.test import TestCase
from core.routers import ShardRouter
from tenants.models import Client

class ShardRoutingTests(TestCase):
    def setUp(self):
        self.router = ShardRouter()
        self.tenant = Client.objects.create(
            name='Test Tenant',
            paid_until='2024-12-31',
            on_trial=True
        )
    
    def test_shard_assignment(self):
        """Test that tenants are assigned to shards correctly."""
        shard = self.router.get_shard_for_tenant(self.tenant.id)
        self.assertIsNotNone(shard)
        self.assertTrue(shard.startswith('shard_'))
    
    def test_read_routing(self):
        """Test that read operations are routed correctly."""
        from tenants.models import TenantUser
        
        db = self.router.db_for_read(TenantUser)
        self.assertIsNotNone(db)
    
    def test_write_routing(self):
        """Test that write operations are routed correctly."""
        from tenants.models import TenantUser
        
        db = self.router.db_for_write(TenantUser)
        self.assertIsNotNone(db)
```

#### **Integration Tests**
```python
# backend/testing/tests/test_cross_shard_queries.py
from django.test import TestCase
from tenants.services import CrossShardQueryService

class CrossShardQueryTests(TestCase):
    def setUp(self):
        self.query_service = CrossShardQueryService()
    
    def test_cross_shard_query_execution(self):
        """Test cross-shard query execution."""
        query = "SELECT COUNT(*) as user_count FROM tenants_tenantuser"
        results = self.query_service.execute_cross_shard_query(query)
        
        self.assertIsInstance(results, list)
    
    def test_aggregation_across_shards(self):
        """Test data aggregation across shards."""
        aggregation_query = """
            SELECT 
                COUNT(*) as total_users,
                COUNT(CASE WHEN is_active = true THEN 1 END) as active_users
            FROM tenants_tenantuser
        """
        
        aggregated_data = self.query_service.aggregate_cross_shard_data(
            aggregation_query
        )
        
        self.assertIn('total_users', aggregated_data)
        self.assertIn('active_users', aggregated_data)
```

#### **Performance Tests**
```python
# backend/testing/tests/test_shard_routing_performance.py
import time
from django.test import TestCase
from core.routers import ShardRouter

class ShardRoutingPerformanceTests(TestCase):
    def setUp(self):
        self.router = ShardRouter()
    
    def test_shard_routing_performance(self):
        """Test that shard routing performs within requirements."""
        start_time = time.time()
        
        # Perform multiple shard routing operations
        for i in range(100):
            shard = self.router.get_shard_for_tenant(i)
        
        routing_time = time.time() - start_time
        self.assertLess(routing_time, 0.01)  # Under 10ms for 100 operations
```

### **Success Criteria**

#### **Technical Requirements**
- [ ] Shard router implemented
- [ ] Cross-shard query handling working
- [ ] Shard health monitoring active
- [ ] Failover mechanisms tested
- [ ] Performance optimization achieved
- [ ] Load balancing configured

#### **Performance Requirements**
- [ ] Query routing response time under 10ms
- [ ] Cross-shard query optimization achieved
- [ ] Efficient shard selection working
- [ ] Minimal routing overhead maintained

#### **Operational Requirements**
- [ ] Automated shard management active
- [ ] Health monitoring configured
- [ ] Failover procedures tested
- [ ] Performance monitoring active

### **Next Steps**

After implementing shard routing, proceed to:
1. **Database Migration Strategies** - Migration planning and execution
2. **Performance Optimization** - Query optimization and caching
3. **Monitoring and Alerting** - Shard health monitoring
4. **Backup and Recovery** - Shard-specific backup strategies

### **Cross-Reference Documentation**

This document references and is referenced by:
- `DATABASE_SHARDING_OVERVIEW.md` - Database sharding overview
- `HORIZONTAL_SHARDING.md` - Horizontal sharding implementation
- `VERTICAL_SHARDING.md` - Vertical sharding implementation
- `MIGRATION_STRATEGIES.md` - Migration strategies
- `PHASE_8_REVIEW_ENHANCEMENT.md` - Production configuration 