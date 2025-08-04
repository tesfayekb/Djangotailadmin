# Vertical Sharding Implementation
## Complete Guide to Vertical Database Sharding

### Overview

This document provides the complete implementation guide for vertical database sharding in the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `DATABASE_SHARDING_OVERVIEW.md` - Database sharding overview
- `HORIZONTAL_SHARDING.md` - Horizontal sharding implementation
- `SHARD_ROUTING.md` - Shard routing implementation
- `MIGRATION_STRATEGIES.md` - Database migration strategies

### **Vertical Sharding Strategy**

#### **Database Separation by Functionality**
**Purpose:** Split database by functionality (users, analytics, logs)
- [ ] Separate user data from analytics data
- [ ] Implement cross-database joins
- [ ] Set up data synchronization
- [ ] Configure backup strategies per shard

**Database Separation:**
```python
# backend/core/settings/vertical_sharding.py
DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': 'saas_main',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    },
    'users': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'saas_users',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    },
    'analytics': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'saas_analytics',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    },
    'logs': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'saas_logs',
        'USER': 'postgres',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    },
}
```

#### **Model Distribution**
**User Models (users database):**
```python
# backend/users/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    tenant_id = models.IntegerField()
    profile_data = models.JSONField(default=dict)
    preferences = models.JSONField(default=dict)
    
    class Meta:
        app_label = 'users'
        db_table = 'users_user'

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(blank=True)
    
    class Meta:
        app_label = 'users'
        db_table = 'users_profile'
```

**Analytics Models (analytics database):**
```python
# backend/analytics/models.py
from django.db import models

class UserActivity(models.Model):
    user_id = models.IntegerField()
    tenant_id = models.IntegerField()
    activity_type = models.CharField(max_length=50)
    timestamp = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict)
    
    class Meta:
        app_label = 'analytics'
        db_table = 'analytics_user_activity'

class PageView(models.Model):
    user_id = models.IntegerField()
    tenant_id = models.IntegerField()
    page_url = models.URLField()
    session_id = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        app_label = 'analytics'
        db_table = 'analytics_page_view'
```

**Log Models (logs database):**
```python
# backend/logs/models.py
from django.db import models

class SystemLog(models.Model):
    level = models.CharField(max_length=10)
    message = models.TextField()
    tenant_id = models.IntegerField(null=True)
    user_id = models.IntegerField(null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict)
    
    class Meta:
        app_label = 'logs'
        db_table = 'logs_system_log'

class AuditLog(models.Model):
    action = models.CharField(max_length=50)
    resource_type = models.CharField(max_length=50)
    resource_id = models.IntegerField()
    tenant_id = models.IntegerField()
    user_id = models.IntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)
    changes = models.JSONField(default=dict)
    
    class Meta:
        app_label = 'logs'
        db_table = 'logs_audit_log'
```

#### **Database Router for Vertical Sharding**
**Vertical Sharding Router:**
```python
# backend/core/routers.py
class VerticalShardingRouter:
    def db_for_read(self, model, **hints):
        """Route read operations to appropriate database."""
        if hasattr(model, '_meta'):
            app_label = model._meta.app_label
            if app_label == 'users':
                return 'users'
            elif app_label == 'analytics':
                return 'analytics'
            elif app_label == 'logs':
                return 'logs'
        return 'default'
    
    def db_for_write(self, model, **hints):
        """Route write operations to appropriate database."""
        if hasattr(model, '_meta'):
            app_label = model._meta.app_label
            if app_label == 'users':
                return 'users'
            elif app_label == 'analytics':
                return 'analytics'
            elif app_label == 'logs':
                return 'logs'
        return 'default'
    
    def allow_relation(self, obj1, obj2, **hints):
        """Allow relations between objects in the same database."""
        return True
    
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """Allow migrations on appropriate databases."""
        if app_label == 'users':
            return db == 'users'
        elif app_label == 'analytics':
            return db == 'analytics'
        elif app_label == 'logs':
            return db == 'logs'
        return db == 'default'
```

### **Implementation Requirements**

#### **Technical Requirements**
- [ ] Database separation by functionality
- [ ] Cross-database query optimization
- [ ] Data synchronization mechanisms
- [ ] Backup strategies per database
- [ ] Monitoring and alerting per database
- [ ] Migration strategies for each database

#### **Performance Requirements**
- [ ] Cross-database query response time under 500ms
- [ ] Efficient data synchronization
- [ ] Minimal data transfer between databases
- [ ] Optimized backup and recovery

#### **Operational Requirements**
- [ ] Automated database management
- [ ] Database health monitoring
- [ ] Automated failover procedures
- [ ] Scaling capabilities per database

### **Testing Strategy**

#### **Unit Tests**
```python
# backend/testing/tests/test_vertical_sharding.py
from django.test import TestCase
from users.models import User
from analytics.models import UserActivity
from logs.models import SystemLog

class VerticalShardingTests(TestCase):
    def test_user_database_routing(self):
        """Test that user models route to users database."""
        user = User.objects.create(
            username='testuser',
            email='test@example.com',
            tenant_id=1
        )
        self.assertEqual(user._meta.app_label, 'users')
    
    def test_analytics_database_routing(self):
        """Test that analytics models route to analytics database."""
        activity = UserActivity.objects.create(
            user_id=1,
            tenant_id=1,
            activity_type='login'
        )
        self.assertEqual(activity._meta.app_label, 'analytics')
    
    def test_logs_database_routing(self):
        """Test that log models route to logs database."""
        log = SystemLog.objects.create(
            level='INFO',
            message='Test log message',
            tenant_id=1
        )
        self.assertEqual(log._meta.app_label, 'logs')
```

#### **Integration Tests**
```python
# backend/testing/tests/test_cross_database_queries.py
from django.test import TestCase
from django.db import connections
from users.models import User
from analytics.models import UserActivity

class CrossDatabaseQueryTests(TestCase):
    def test_cross_database_user_activity(self):
        """Test cross-database queries between users and analytics."""
        # Create user in users database
        user = User.objects.create(
            username='testuser',
            email='test@example.com',
            tenant_id=1
        )
        
        # Create activity in analytics database
        activity = UserActivity.objects.create(
            user_id=user.id,
            tenant_id=1,
            activity_type='login'
        )
        
        # Test cross-database query
        with connections['analytics'].cursor() as cursor:
            cursor.execute("""
                SELECT u.username, a.activity_type 
                FROM users_user u 
                JOIN analytics_user_activity a ON u.id = a.user_id 
                WHERE u.id = %s
            """, [user.id])
            result = cursor.fetchone()
            self.assertIsNotNone(result)
```

#### **Performance Tests**
```python
# backend/testing/tests/test_vertical_sharding_performance.py
import time
from django.test import TestCase
from users.models import User
from analytics.models import UserActivity

class VerticalShardingPerformanceTests(TestCase):
    def test_cross_database_query_performance(self):
        """Test that cross-database queries perform within requirements."""
        # Create test data
        user = User.objects.create(
            username='testuser',
            email='test@example.com',
            tenant_id=1
        )
        
        for i in range(100):
            UserActivity.objects.create(
                user_id=user.id,
                tenant_id=1,
                activity_type=f'activity_{i}'
            )
        
        start_time = time.time()
        
        # Perform cross-database query
        activities = UserActivity.objects.filter(user_id=user.id)
        list(activities)  # Force evaluation
        
        query_time = time.time() - start_time
        self.assertLess(query_time, 0.5)  # Under 500ms
```

### **Success Criteria**

#### **Technical Requirements**
- [ ] Vertical sharding implemented
- [ ] Database separation working correctly
- [ ] Cross-database queries optimized
- [ ] Data synchronization active
- [ ] Monitoring systems configured
- [ ] Backup strategies implemented

#### **Performance Requirements**
- [ ] Cross-database queries under 500ms response time
- [ ] Data synchronization efficient
- [ ] Minimal data transfer overhead
- [ ] Backup and recovery optimized

#### **Operational Requirements**
- [ ] Automated database management
- [ ] Health monitoring active
- [ ] Failover procedures tested
- [ ] Scaling capabilities verified

### **Next Steps**

After implementing vertical sharding, proceed to:
1. **Shard Routing** - Advanced routing strategies
2. **Cross-Database Queries** - Optimize multi-database operations
3. **Data Synchronization** - Real-time data consistency
4. **Database Monitoring** - Health and performance monitoring

### **Cross-Reference Documentation**

This document references and is referenced by:
- `DATABASE_SHARDING_OVERVIEW.md` - Database sharding overview
- `HORIZONTAL_SHARDING.md` - Horizontal sharding implementation
- `SHARD_ROUTING.md` - Shard routing implementation
- `MIGRATION_STRATEGIES.md` - Migration strategies
- `PHASE_8_REVIEW_ENHANCEMENT.md` - Production configuration 