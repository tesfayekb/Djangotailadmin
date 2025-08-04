# Background Tasks System Implementation
## Complete Background Tasks System for Multi-Tenant SaaS

### Overview

This document provides the complete implementation details for the background tasks system in the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `production/BACKGROUND_TASKS_CORE.md` - Background tasks core implementation
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order guide
- `ENTERPRISE_LOGGING_SYSTEM.md` - Logging system implementation
- `ENTERPRISE_SECURITY_SYSTEM.md` - Security system implementation

### **⚙️ Background Tasks Architecture**

#### **Core Components**
1. **Celery Worker** - Task execution engine
2. **Redis Broker** - Message queue and result backend
3. **Task Scheduling** - Periodic task management
4. **Task Monitoring** - Task execution tracking
5. **Error Handling** - Task failure management
6. **Multi-Tenant Support** - Tenant-aware task execution

#### **Implementation Strategy**
```python
# backend/core/celery.py
import os
from celery import Celery
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

app = Celery('saas_project')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Configure Redis as broker and result backend
app.conf.update(
    broker_url=settings.REDIS_URL,
    result_backend=settings.REDIS_URL,
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
)
```

### **🔧 Task Implementation**

#### **Base Task Class**
```python
# backend/tasks/base.py
from celery import Task
from django_tenants.utils import tenant_context
from tenants.models import Client
import logging

logger = logging.getLogger(__name__)

class TenantAwareTask(Task):
    """Base task class with tenant awareness."""
    
    def __call__(self, *args, **kwargs):
        tenant_id = kwargs.pop('tenant_id', None)
        
        if tenant_id:
            try:
                tenant = Client.objects.get(id=tenant_id)
                with tenant_context(tenant):
                    return super().__call__(*args, **kwargs)
            except Client.DoesNotExist:
                logger.error(f"Tenant {tenant_id} not found")
                raise
        else:
            return super().__call__(*args, **kwargs)
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure."""
        logger.error(f"Task {task_id} failed: {exc}")
        super().on_failure(exc, task_id, args, kwargs, einfo)
    
    def on_success(self, retval, task_id, args, kwargs):
        """Handle task success."""
        logger.info(f"Task {task_id} completed successfully")
        super().on_success(retval, task_id, args, kwargs)
```

#### **Email Task Implementation**
```python
# backend/tasks/email.py
from .base import TenantAwareTask
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string

class SendEmailTask(TenantAwareTask):
    name = 'send_email'
    
    def run(self, to_email, subject, template_name, context=None, tenant_id=None):
        """Send email using template."""
        try:
            html_content = render_to_string(f'emails/{template_name}.html', context or {})
            text_content = render_to_string(f'emails/{template_name}.txt', context or {})
            
            send_mail(
                subject=subject,
                message=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[to_email],
                html_message=html_content,
                fail_silently=False
            )
            
            return {'status': 'success', 'email': to_email}
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            raise
```

#### **Data Processing Task**
```python
# backend/tasks/data_processing.py
from .base import TenantAwareTask
from django.db import transaction
from tenants.models import TenantUser
import pandas as pd

class ProcessUserDataTask(TenantAwareTask):
    name = 'process_user_data'
    
    def run(self, user_ids, operation, tenant_id=None):
        """Process user data in background."""
        try:
            users = TenantUser.objects.filter(id__in=user_ids)
            
            if operation == 'export':
                return self.export_user_data(users)
            elif operation == 'import':
                return self.import_user_data(users)
            else:
                raise ValueError(f"Unknown operation: {operation}")
        except Exception as e:
            logger.error(f"Failed to process user data: {e}")
            raise
    
    def export_user_data(self, users):
        """Export user data to CSV."""
        data = []
        for user in users:
            data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_active': user.is_active,
                'date_joined': user.date_joined.isoformat()
            })
        
        df = pd.DataFrame(data)
        filename = f"user_export_{timezone.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = f"/tmp/{filename}"
        df.to_csv(filepath, index=False)
        
        return {'status': 'success', 'filepath': filepath, 'filename': filename}
```

### **⏰ Scheduled Tasks**

#### **Periodic Task Configuration**
```python
# backend/tasks/scheduled.py
from celery.schedules import crontab
from .base import TenantAwareTask
from django.utils import timezone
from datetime import timedelta

class CleanupExpiredSessionsTask(TenantAwareTask):
    name = 'cleanup_expired_sessions'
    
    def run(self, tenant_id=None):
        """Clean up expired user sessions."""
        from django.contrib.sessions.models import Session
        
        expired_sessions = Session.objects.filter(
            expire_date__lt=timezone.now()
        )
        count = expired_sessions.count()
        expired_sessions.delete()
        
        logger.info(f"Cleaned up {count} expired sessions")
        return {'status': 'success', 'cleaned_sessions': count}

class GenerateReportsTask(TenantAwareTask):
    name = 'generate_reports'
    
    def run(self, report_type, tenant_id=None):
        """Generate periodic reports."""
        if report_type == 'user_activity':
            return self.generate_user_activity_report()
        elif report_type == 'system_health':
            return self.generate_system_health_report()
        else:
            raise ValueError(f"Unknown report type: {report_type}")
    
    def generate_user_activity_report(self):
        """Generate user activity report."""
        from django.db.models import Count
        from django.utils import timezone
        from datetime import timedelta
        
        last_week = timezone.now() - timedelta(days=7)
        
        # Get user activity data
        user_activity = TenantUser.objects.filter(
            last_login_at__gte=last_week
        ).aggregate(
            active_users=Count('id'),
            total_logins=Count('last_login_at')
        )
        
        return {
            'status': 'success',
            'report_type': 'user_activity',
            'data': user_activity
        }
```

#### **Celery Beat Schedule**
```python
# backend/core/settings/base.py
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'cleanup-expired-sessions': {
        'task': 'cleanup_expired_sessions',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
    },
    'generate-daily-reports': {
        'task': 'generate_reports',
        'schedule': crontab(hour=6, minute=0),  # Daily at 6 AM
        'args': ('user_activity',),
    },
    'backup-database': {
        'task': 'backup_database',
        'schedule': crontab(hour=1, minute=0),  # Daily at 1 AM
    },
    'cleanup-old-logs': {
        'task': 'cleanup_old_logs',
        'schedule': crontab(hour=3, minute=0),  # Daily at 3 AM
    },
}
```

### **📊 Task Monitoring and Management**

#### **Task Monitoring Service**
```python
# backend/tasks/monitoring.py
from celery.result import AsyncResult
from django.core.cache import cache
from django.utils import timezone
import json

class TaskMonitoringService:
    @staticmethod
    def get_task_status(task_id):
        """Get task status and result."""
        result = AsyncResult(task_id)
        return {
            'task_id': task_id,
            'status': result.status,
            'result': result.result if result.ready() else None,
            'date_done': result.date_done,
            'traceback': result.traceback if result.failed() else None
        }
    
    @staticmethod
    def get_active_tasks():
        """Get list of active tasks."""
        from celery import current_app
        
        inspector = current_app.control.inspect()
        active_tasks = inspector.active()
        
        return active_tasks or {}
    
    @staticmethod
    def cancel_task(task_id):
        """Cancel a running task."""
        result = AsyncResult(task_id)
        if result.state in ['PENDING', 'STARTED']:
            result.revoke(terminate=True)
            return {'status': 'cancelled', 'task_id': task_id}
        else:
            return {'status': 'not_cancellable', 'task_id': task_id}
    
    @staticmethod
    def get_task_metrics():
        """Get task execution metrics."""
        from django.db.models import Count
        from .models import TaskExecution
        
        today = timezone.now().date()
        
        metrics = TaskExecution.objects.filter(
            created_at__date=today
        ).aggregate(
            total_tasks=Count('id'),
            successful_tasks=Count('id', filter=models.Q(status='SUCCESS')),
            failed_tasks=Count('id', filter=models.Q(status='FAILURE')),
        )
        
        return metrics
```

#### **Task Execution Model**
```python
# backend/tasks/models.py
from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

class TaskExecution(models.Model):
    TASK_STATUS = [
        ('PENDING', 'Pending'),
        ('STARTED', 'Started'),
        ('SUCCESS', 'Success'),
        ('FAILURE', 'Failure'),
        ('RETRY', 'Retry'),
        ('REVOKED', 'Revoked'),
    ]
    
    task_id = models.CharField(max_length=255, unique=True)
    task_name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=TASK_STATUS, default='PENDING')
    args = models.JSONField(default=list)
    kwargs = models.JSONField(default=dict)
    result = models.JSONField(null=True, blank=True)
    traceback = models.TextField(blank=True)
    tenant = models.ForeignKey('tenants.Client', on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['task_id']),
            models.Index(fields=['status']),
            models.Index(fields=['tenant']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.task_name} - {self.status} - {self.task_id}"
```

### **🔗 Cross-Reference Updates**

This document is referenced by:
- `production/BACKGROUND_TASKS_CORE.md` - Background tasks core implementation
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order
- `ENTERPRISE_LOGGING_SYSTEM.md` - Logging system
- `ENTERPRISE_SECURITY_SYSTEM.md` - Security system

### **📋 Implementation Checklist**

#### **Background Tasks Implementation**
- [ ] Set up Celery with Redis broker
- [ ] Create tenant-aware base task class
- [ ] Implement email sending tasks
- [ ] Add data processing tasks
- [ ] Create scheduled periodic tasks
- [ ] Implement task monitoring service
- [ ] Add task execution tracking
- [ ] Create task management API
- [ ] Add error handling and retries
- [ ] Implement task result storage

#### **Testing Requirements**
- [ ] Unit tests for task execution
- [ ] Integration tests for Celery workers
- [ ] Performance tests for task processing
- [ ] Monitoring tests for task tracking
- [ ] Error handling tests
- [ ] Scheduled task tests
- [ ] Multi-tenant task tests
- [ ] Task cancellation tests

### **🎯 Success Criteria**

#### **Background Tasks Requirements**
- [ ] Celery worker configuration
- [ ] Redis broker setup
- [ ] Tenant-aware task execution
- [ ] Scheduled periodic tasks
- [ ] Task monitoring and management
- [ ] Error handling and retries
- [ ] Task result storage
- [ ] Performance optimization
- [ ] Multi-tenant support
- [ ] Comprehensive testing

This background tasks system provides robust asynchronous task processing for the multi-tenant SaaS application, ensuring efficient handling of time-consuming operations and scheduled maintenance tasks. 