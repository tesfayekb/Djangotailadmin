# Monitoring Configuration Implementation
## Phase 8: Complete Monitoring and Observability Setup

### Overview

This document provides the complete monitoring configuration implementation for the multi-tenant SaaS application, including monitoring setup, logging configuration, alerting systems, and observability tools.

### **1. Monitoring Infrastructure**

#### **Prometheus Configuration**
```yaml
# monitoring/prometheus/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "alert_rules.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

scrape_configs:
  - job_name: 'django-backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: '/metrics/'
    scrape_interval: 10s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres:5432']
    metrics_path: '/metrics'
    scrape_interval: 30s

  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']
    metrics_path: '/metrics'
    scrape_interval: 30s

  - job_name: 'nginx'
    static_configs:
      - targets: ['nginx:80']
    metrics_path: '/nginx_status'
    scrape_interval: 10s

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['node-exporter:9100']
    scrape_interval: 30s
```

#### **Alert Rules Configuration**
```yaml
# monitoring/prometheus/alert_rules.yml
groups:
  - name: django_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(django_http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors per second"

      - alert: HighResponseTime
        expr: histogram_quantile(0.95, rate(django_http_requests_duration_seconds_bucket[5m])) > 2
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High response time detected"
          description: "95th percentile response time is {{ $value }} seconds"

      - alert: DatabaseConnectionFailed
        expr: up{job="postgres"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Database connection failed"
          description: "PostgreSQL database is down"

      - alert: RedisConnectionFailed
        expr: up{job="redis"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Redis connection failed"
          description: "Redis cache is down"

      - alert: HighMemoryUsage
        expr: (node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage"
          description: "Memory usage is {{ $value | humanizePercentage }}"

      - alert: HighCPUUsage
        expr: 100 - (avg by(instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage"
          description: "CPU usage is {{ $value }}%"
```

### **2. Django Monitoring Integration**

#### **Django Prometheus Integration**
```python
# backend/core/monitoring/prometheus.py
from prometheus_client import Counter, Histogram, Gauge
from django.conf import settings
import time

# Request metrics
REQUEST_COUNT = Counter(
    'django_http_requests_total',
    'Total number of HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'django_http_requests_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

# Database metrics
DB_QUERY_COUNT = Counter(
    'django_db_queries_total',
    'Total number of database queries',
    ['database', 'operation']
)

DB_QUERY_DURATION = Histogram(
    'django_db_queries_duration_seconds',
    'Database query duration in seconds',
    ['database', 'operation']
)

# Cache metrics
CACHE_HIT_COUNT = Counter(
    'django_cache_hits_total',
    'Total number of cache hits',
    ['cache_name']
)

CACHE_MISS_COUNT = Counter(
    'django_cache_misses_total',
    'Total number of cache misses',
    ['cache_name']
)

# Business metrics
ACTIVE_USERS = Gauge(
    'django_active_users',
    'Number of active users',
    ['tenant']
)

TENANT_COUNT = Gauge(
    'django_tenant_count',
    'Number of tenants'
)

class PrometheusMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()
        
        response = self.get_response(request)
        
        # Record request metrics
        duration = time.time() - start_time
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.path,
            status=response.status_code
        ).inc()
        
        REQUEST_DURATION.labels(
            method=request.method,
            endpoint=request.path
        ).observe(duration)
        
        return response

class DatabaseMetricsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.db import connection
        
        initial_queries = len(connection.queries)
        start_time = time.time()
        
        response = self.get_response(request)
        
        # Record database metrics
        final_queries = len(connection.queries)
        query_count = final_queries - initial_queries
        duration = time.time() - start_time
        
        if query_count > 0:
            DB_QUERY_COUNT.labels(
                database='default',
                operation='read'
            ).inc(query_count)
            
            DB_QUERY_DURATION.labels(
                database='default',
                operation='read'
            ).observe(duration)
        
        return response
```

#### **Custom Metrics**
```python
# backend/app_main/metrics.py
from prometheus_client import Gauge, Counter, Histogram
from django.core.cache import cache
from django.contrib.auth import get_user_model
from tenants.models import Client

# User metrics
USER_REGISTRATION_COUNT = Counter(
    'django_user_registrations_total',
    'Total number of user registrations',
    ['tenant']
)

USER_LOGIN_COUNT = Counter(
    'django_user_logins_total',
    'Total number of user logins',
    ['tenant']
)

# Tenant metrics
TENANT_CREATION_COUNT = Counter(
    'django_tenant_creations_total',
    'Total number of tenant creations'
)

TENANT_ACTIVE_USERS = Gauge(
    'django_tenant_active_users',
    'Number of active users per tenant',
    ['tenant']
)

# API metrics
API_REQUEST_COUNT = Counter(
    'django_api_requests_total',
    'Total number of API requests',
    ['endpoint', 'method', 'status']
)

API_REQUEST_DURATION = Histogram(
    'django_api_requests_duration_seconds',
    'API request duration in seconds',
    ['endpoint', 'method']
)

def update_tenant_metrics():
    """Update tenant-related metrics."""
    User = get_user_model()
    
    # Update tenant count
    tenant_count = Client.objects.count()
    TENANT_COUNT.set(tenant_count)
    
    # Update active users per tenant
    for tenant in Client.objects.all():
        active_users = User.objects.filter(
            tenantuser__tenant=tenant,
            is_active=True
        ).count()
        TENANT_ACTIVE_USERS.labels(tenant=tenant.schema_name).set(active_users)

def record_user_registration(user, tenant):
    """Record user registration metric."""
    USER_REGISTRATION_COUNT.labels(tenant=tenant.schema_name).inc()

def record_user_login(user, tenant):
    """Record user login metric."""
    USER_LOGIN_COUNT.labels(tenant=tenant.schema_name).inc()

def record_api_request(endpoint, method, status, duration):
    """Record API request metric."""
    API_REQUEST_COUNT.labels(
        endpoint=endpoint,
        method=method,
        status=status
    ).inc()
    
    API_REQUEST_DURATION.labels(
        endpoint=endpoint,
        method=method
    ).observe(duration)
```

### **3. Logging Configuration**

#### **Structured Logging Setup**
```python
# backend/core/logging/structured_logger.py
import logging
import json
from datetime import datetime
from django.conf import settings
from django.core.cache import cache

class StructuredLogger:
    def __init__(self, name):
        self.logger = logging.getLogger(name)
    
    def log_event(self, event_type, message, **kwargs):
        """Log structured event."""
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': event_type,
            'message': message,
            'level': 'INFO',
            'service': 'django-backend',
            **kwargs
        }
        
        self.logger.info(json.dumps(log_data))
    
    def log_error(self, error_type, message, error=None, **kwargs):
        """Log structured error."""
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'error',
            'error_type': error_type,
            'message': message,
            'level': 'ERROR',
            'service': 'django-backend',
            **kwargs
        }
        
        if error:
            log_data['error'] = {
                'type': type(error).__name__,
                'message': str(error),
                'traceback': getattr(error, '__traceback__', None)
            }
        
        self.logger.error(json.dumps(log_data))
    
    def log_performance(self, operation, duration, **kwargs):
        """Log performance metrics."""
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'performance',
            'operation': operation,
            'duration_ms': duration * 1000,
            'level': 'INFO',
            'service': 'django-backend',
            **kwargs
        }
        
        self.logger.info(json.dumps(log_data))

class AuditLogger:
    def __init__(self):
        self.logger = logging.getLogger('audit')
    
    def log_user_action(self, user, action, resource=None, **kwargs):
        """Log user actions for audit purposes."""
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'user_action',
            'user_id': user.id,
            'username': user.username,
            'action': action,
            'resource': resource,
            'tenant': getattr(user, 'current_tenant', None),
            **kwargs
        }
        
        self.logger.info(json.dumps(log_data))
    
    def log_security_event(self, event_type, user=None, **kwargs):
        """Log security events."""
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'security_event',
            'security_event_type': event_type,
            'user_id': user.id if user else None,
            'username': user.username if user else None,
            **kwargs
        }
        
        self.logger.warning(json.dumps(log_data))

# Usage examples
logger = StructuredLogger('app_main')
audit_logger = AuditLogger()

def log_user_action(user, action, **kwargs):
    logger.log_event(
        'user_action',
        f"User {user.username} performed {action}",
        user_id=user.id,
        action=action,
        **kwargs
    )
    
    audit_logger.log_user_action(user, action, **kwargs)

def log_api_request(request, response, duration):
    logger.log_performance(
        'api_request',
        duration,
        method=request.method,
        path=request.path,
        status_code=response.status_code,
        user_id=getattr(request.user, 'id', None),
        tenant=getattr(request, 'tenant', None),
    )
```

### **4. Grafana Dashboard Configuration**

#### **Django Application Dashboard**
```json
{
  "dashboard": {
    "id": null,
    "title": "Django Application Metrics",
    "tags": ["django", "saas"],
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(django_http_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ],
        "yAxes": [
          {
            "label": "Requests per second",
            "min": 0
          }
        ]
      },
      {
        "id": 2,
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(django_http_requests_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          },
          {
            "expr": "histogram_quantile(0.50, rate(django_http_requests_duration_seconds_bucket[5m]))",
            "legendFormat": "50th percentile"
          }
        ],
        "yAxes": [
          {
            "label": "Response time (seconds)",
            "min": 0
          }
        ]
      },
      {
        "id": 3,
        "title": "Error Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(django_http_requests_total{status=~\"5..\"}[5m])",
            "legendFormat": "5xx errors"
          },
          {
            "expr": "rate(django_http_requests_total{status=~\"4..\"}[5m])",
            "legendFormat": "4xx errors"
          }
        ],
        "yAxes": [
          {
            "label": "Errors per second",
            "min": 0
          }
        ]
      },
      {
        "id": 4,
        "title": "Active Users by Tenant",
        "type": "table",
        "targets": [
          {
            "expr": "django_tenant_active_users",
            "format": "table"
          }
        ]
      },
      {
        "id": 5,
        "title": "Database Query Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(django_db_queries_total[5m])",
            "legendFormat": "{{operation}}"
          }
        ],
        "yAxes": [
          {
            "label": "Queries per second",
            "min": 0
          }
        ]
      },
      {
        "id": 6,
        "title": "Cache Hit Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(django_cache_hits_total[5m]) / (rate(django_cache_hits_total[5m]) + rate(django_cache_misses_total[5m]))",
            "legendFormat": "Hit rate"
          }
        ],
        "yAxes": [
          {
            "label": "Hit rate",
            "min": 0,
            "max": 1
          }
        ]
      }
    ],
    "time": {
      "from": "now-1h",
      "to": "now"
    },
    "refresh": "10s"
  }
}
```

### **5. Alerting Configuration**

#### **AlertManager Configuration**
```yaml
# monitoring/alertmanager/alertmanager.yml
global:
  smtp_smarthost: 'localhost:587'
  smtp_from: 'alerts@yourapp.com'
  smtp_auth_username: 'alerts@yourapp.com'
  smtp_auth_password: 'your-email-password'

route:
  group_by: ['alertname']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'web.hook'

receivers:
  - name: 'web.hook'
    webhook_configs:
      - url: 'http://127.0.0.1:5001/'

  - name: 'email'
    email_configs:
      - to: 'admin@yourapp.com'
        send_resolved: true

  - name: 'slack'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
        channel: '#alerts'
        send_resolved: true

inhibit_rules:
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'dev', 'instance']
```

### **6. Health Check Endpoints**

#### **Comprehensive Health Checks**
```python
# backend/app_main/views/health_views.py
from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache
from django.conf import settings
import redis
import psutil
import os
from datetime import datetime

def health_check(request):
    """Basic health check endpoint."""
    return JsonResponse({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'django-backend'
    })

def detailed_health_check(request):
    """Detailed health check with system metrics."""
    health_status = {
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'django-backend',
        'checks': {}
    }
    
    # Database check
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        health_status['checks']['database'] = 'healthy'
    except Exception as e:
        health_status['checks']['database'] = f'unhealthy: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    # Cache check
    try:
        cache.set('health_check', 'ok', 10)
        if cache.get('health_check') == 'ok':
            health_status['checks']['cache'] = 'healthy'
        else:
            health_status['checks']['cache'] = 'unhealthy'
            health_status['status'] = 'unhealthy'
    except Exception as e:
        health_status['checks']['cache'] = f'unhealthy: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    # Redis check
    try:
        redis_client = redis.from_url(settings.REDIS_URL)
        redis_client.ping()
        health_status['checks']['redis'] = 'healthy'
    except Exception as e:
        health_status['checks']['redis'] = f'unhealthy: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    # System metrics
    health_status['system'] = {
        'cpu_percent': psutil.cpu_percent(),
        'memory_percent': psutil.virtual_memory().percent,
        'disk_percent': psutil.disk_usage('/').percent,
        'load_average': os.getloadavg() if hasattr(os, 'getloadavg') else None,
    }
    
    return JsonResponse(health_status)

def readiness_check(request):
    """Readiness check for Kubernetes."""
    return JsonResponse({
        'status': 'ready',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'django-backend'
    })

def liveness_check(request):
    """Liveness check for Kubernetes."""
    return JsonResponse({
        'status': 'alive',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'django-backend'
    })

def metrics_endpoint(request):
    """Prometheus metrics endpoint."""
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    from django.http import HttpResponse
    
    return HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)
```

### **7. Integration Checklist**

#### **Monitoring Configuration Integration**
- [ ] **Prometheus Setup**: Prometheus configured and running
- [ ] **Grafana Setup**: Grafana dashboards configured
- [ ] **AlertManager**: Alerting system configured
- [ ] **Django Metrics**: Django metrics integration implemented
- [ ] **Custom Metrics**: Business metrics implemented
- [ ] **Structured Logging**: Structured logging implemented
- [ ] **Health Checks**: Health check endpoints implemented
- [ ] **Audit Logging**: Audit logging implemented
- [ ] **Performance Monitoring**: Performance metrics configured
- [ ] **Error Tracking**: Error tracking configured

### **8. References**

- **Prometheus Documentation**: [https://prometheus.io/docs/](https://prometheus.io/docs/)
- **Grafana Documentation**: [https://grafana.com/docs/](https://grafana.com/docs/)
- **Django Monitoring**: [https://docs.djangoproject.com/en/4.2/topics/logging/](https://docs.djangoproject.com/en/4.2/topics/logging/)
- **Structured Logging**: [https://12factor.net/logs](https://12factor.net/logs) 