# Monitoring and Observability Setup
## Complete Monitoring and Observability for Multi-Tenant SaaS

### Overview

This document provides the complete monitoring and observability setup for the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `production/MONITORING_CORE.md` - Monitoring core implementation
- `production/MONITORING_OVERVIEW.md` - Monitoring overview
- `production/AUTO_SCALING_OVERVIEW.md` - Auto-scaling overview
- `ENTERPRISE_LOGGING_SYSTEM.md` - Logging system implementation
- `ENTERPRISE_SECURITY_SYSTEM.md` - Security system implementation

### **📊 Monitoring Architecture**

#### **Core Components**
1. **Application Performance Monitoring (APM)** - Request tracing and performance
2. **Infrastructure Monitoring** - Server and resource monitoring
3. **Log Aggregation** - Centralized log collection and analysis
4. **Alerting System** - Proactive issue notification
5. **Dashboard Visualization** - Real-time metrics display
6. **Distributed Tracing** - Request flow tracking

#### **Implementation Strategy**
```yaml
# docker-compose.monitoring.yml
version: '3.8'
services:
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana

  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - "16686:16686"
      - "14268:14268"

  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:7.17.0
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    ports:
      - "9200:9200"
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data

  kibana:
    image: docker.elastic.co/kibana/kibana:7.17.0
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
    depends_on:
      - elasticsearch

volumes:
  prometheus_data:
  grafana_data:
  elasticsearch_data:
```

### **🔍 Application Performance Monitoring**

#### **Django APM Integration**
```python
# backend/core/settings/monitoring.py
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.celery import CeleryIntegration

# Sentry configuration
sentry_sdk.init(
    dsn=config('SENTRY_DSN'),
    integrations=[
        DjangoIntegration(),
        CeleryIntegration(),
    ],
    traces_sample_rate=0.1,
    send_default_pii=True,
)

# Performance monitoring middleware
MIDDLEWARE += [
    'django_prometheus.middleware.PrometheusBeforeMiddleware',
    'django_prometheus.middleware.PrometheusAfterMiddleware',
]

# Prometheus metrics
INSTALLED_APPS += [
    'django_prometheus',
]

# Custom metrics
from django_prometheus.metrics import Counter, Histogram

# Custom counters
user_login_counter = Counter('user_login_total', 'Total user logins')
api_request_counter = Counter('api_requests_total', 'Total API requests', ['endpoint', 'method'])

# Custom histograms
request_duration = Histogram('request_duration_seconds', 'Request duration in seconds')
database_query_duration = Histogram('database_query_duration_seconds', 'Database query duration')
```

#### **Custom Monitoring Middleware**
```python
# backend/core/middleware/monitoring.py
import time
from django.utils.deprecation import MiddlewareMixin
from django_prometheus.metrics import Counter, Histogram
from django.db import connection

class MonitoringMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request.start_time = time.time()
        
        # Track API requests
        if request.path.startswith('/api/'):
            api_request_counter.labels(
                endpoint=request.path,
                method=request.method
            ).inc()
    
    def process_response(self, request, response):
        if hasattr(request, 'start_time'):
            duration = time.time() - request.start_time
            request_duration.observe(duration)
            
            # Track slow requests
            if duration > 1.0:  # 1 second threshold
                logger.warning(f"Slow request: {request.path} took {duration:.2f}s")
        
        return response
    
    def process_exception(self, request, exception):
        # Track exceptions
        logger.error(f"Exception in {request.path}: {exception}")
        return None
```

### **📈 Infrastructure Monitoring**

#### **Prometheus Configuration**
```yaml
# prometheus.yml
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
  - job_name: 'django-app'
    static_configs:
      - targets: ['web:8000']
    metrics_path: '/metrics'
    scrape_interval: 5s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['node-exporter:9100']
```

#### **Alert Rules Configuration**
```yaml
# alert_rules.yml
groups:
  - name: django_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(django_http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors per second"

      - alert: SlowRequests
        expr: histogram_quantile(0.95, rate(request_duration_seconds_bucket[5m])) > 2
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "Slow requests detected"
          description: "95th percentile request duration is {{ $value }}s"

      - alert: DatabaseConnections
        expr: pg_stat_database_numbackends > 80
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "High database connections"
          description: "Database has {{ $value }} active connections"
```

### **🔔 Alerting System**

#### **Alert Manager Configuration**
```yaml
# alertmanager.yml
global:
  resolve_timeout: 5m
  slack_api_url: 'https://hooks.slack.com/services/YOUR_SLACK_WEBHOOK'

route:
  group_by: ['alertname']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'slack-notifications'

receivers:
  - name: 'slack-notifications'
    slack_configs:
      - channel: '#alerts'
        title: '{{ template "slack.title" . }}'
        text: '{{ template "slack.text" . }}'
        send_resolved: true

templates:
  - '/etc/alertmanager/template/*.tmpl'
```

#### **Custom Alert Templates**
```yaml
# slack.title.tmpl
{{ range .Alerts }}
{{ .Annotations.summary }}
{{ end }}

# slack.text.tmpl
{{ range .Alerts }}
*Alert:* {{ .Annotations.summary }}
*Description:* {{ .Annotations.description }}
*Severity:* {{ .Labels.severity }}
*Started:* {{ .StartsAt | since }}
{{ end }}
```

### **📊 Dashboard Configuration**

#### **Grafana Dashboard Setup**
```json
{
  "dashboard": {
    "title": "SaaS Application Dashboard",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(django_http_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ]
      },
      {
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(request_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      },
      {
        "title": "Error Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(django_http_requests_total{status=~\"5..\"}[5m])",
            "legendFormat": "5xx errors"
          }
        ]
      },
      {
        "title": "Database Connections",
        "type": "graph",
        "targets": [
          {
            "expr": "pg_stat_database_numbackends",
            "legendFormat": "Active connections"
          }
        ]
      }
    ]
  }
}
```

### **🔗 Cross-Reference Updates**

This document is referenced by:
- `production/MONITORING_CORE.md` - Monitoring core implementation
- `production/MONITORING_OVERVIEW.md` - Monitoring overview
- `production/AUTO_SCALING_OVERVIEW.md` - Auto-scaling overview
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order
- `ENTERPRISE_LOGGING_SYSTEM.md` - Logging system

### **📋 Implementation Checklist**

#### **Monitoring and Observability Implementation**
- [ ] Set up Prometheus for metrics collection
- [ ] Configure Grafana for dashboard visualization
- [ ] Implement APM with Sentry
- [ ] Set up distributed tracing with Jaeger
- [ ] Configure log aggregation with ELK stack
- [ ] Implement custom metrics and alerts
- [ ] Set up alerting with AlertManager
- [ ] Create monitoring dashboards
- [ ] Configure infrastructure monitoring
- [ ] Implement health check endpoints

#### **Testing Requirements**
- [ ] Metrics collection tests
- [ ] Alert rule validation
- [ ] Dashboard functionality tests
- [ ] APM integration tests
- [ ] Log aggregation tests
- [ ] Performance monitoring tests
- [ ] Alert notification tests
- [ ] Infrastructure monitoring tests

### **🎯 Success Criteria**

#### **Monitoring and Observability Requirements**
- [ ] Real-time metrics collection
- [ ] Comprehensive alerting system
- [ ] Performance monitoring operational
- [ ] Log aggregation functional
- [ ] Dashboard visualization working
- [ ] Distributed tracing enabled
- [ ] Infrastructure monitoring active
- [ ] Custom metrics implemented
- [ ] Alert notifications working
- [ ] Health checks comprehensive

This monitoring and observability setup provides comprehensive monitoring capabilities for the multi-tenant SaaS application, ensuring proper visibility into application performance, infrastructure health, and system reliability. 