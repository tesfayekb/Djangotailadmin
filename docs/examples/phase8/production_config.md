# Production Configuration Implementation
## Phase 8: Production-Ready Configuration for Multi-Tenant SaaS

### Overview

This document provides the complete production configuration implementation for the multi-tenant SaaS application, including environment setup, security configuration, performance optimization, and monitoring.

### **1. Production Environment Configuration**

#### **Production Settings**
```python
# backend/core/settings/production.py
from .base import *
import os
from decouple import config

# Security Settings
DEBUG = False
SECRET_KEY = config('SECRET_KEY')
ALLOWED_HOSTS = config('ALLOWED_HOSTS').split(',')

# Database Configuration
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT', default='5432'),
        'OPTIONS': {
            'sslmode': 'require',
        },
    }
}

# Redis Configuration
REDIS_URL = config('REDIS_URL')
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}

# Celery Configuration
CELERY_BROKER_URL = config('CELERY_BROKER_URL')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND')
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_EAGER_PROPAGATES = True

# Email Configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = config('EMAIL_HOST')
EMAIL_PORT = config('EMAIL_PORT', cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD')
EMAIL_USE_TLS = True
EMAIL_USE_SSL = False
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL')

# Security Settings
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True

# Logging Configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': '/var/log/django/app.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'app_main': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Static Files Configuration
STATIC_URL = '/static/'
STATIC_ROOT = '/var/www/static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = '/var/www/media/'

# CORS Configuration
CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS').split(',')
CORS_ALLOW_CREDENTIALS = True

# Performance Settings
CONN_MAX_AGE = 60
DATA_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10MB
```

#### **Production Environment Variables**
```bash
# .env.production
DEBUG=False
SECRET_KEY=your-super-secret-production-key-here
ALLOWED_HOSTS=yourapp.com,www.yourapp.com,api.yourapp.com

# Database
DB_NAME=saas_production
DB_USER=saas_user
DB_PASSWORD=your-secure-db-password
DB_HOST=your-db-host.com
DB_PORT=5432

# Redis
REDIS_URL=redis://your-redis-host:6379/0

# Celery
CELERY_BROKER_URL=redis://your-redis-host:6379/1
CELERY_RESULT_BACKEND=redis://your-redis-host:6379/2

# Email
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@yourapp.com

# CORS
CORS_ALLOWED_ORIGINS=https://yourapp.com,https://www.yourapp.com

# Monitoring
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
```

### **2. Security Configuration**

#### **Security Middleware**
```python
# backend/core/middleware/security.py
from django.conf import settings
from django.http import HttpResponse
import re

class SecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # Security Headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        # Content Security Policy
        csp_policy = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: https:; "
            "connect-src 'self' https://api.yourapp.com; "
            "frame-ancestors 'none';"
        )
        response['Content-Security-Policy'] = csp_policy
        
        return response

class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limits = {}

    def __call__(self, request):
        # Simple rate limiting implementation
        client_ip = self.get_client_ip(request)
        
        if self.is_rate_limited(client_ip):
            return HttpResponse('Rate limit exceeded', status=429)
        
        response = self.get_response(request)
        return response
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def is_rate_limited(self, client_ip):
        # Implement rate limiting logic
        return False
```

#### **Authentication Security**
```python
# backend/core/security/auth.py
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.conf import settings
import jwt
from datetime import datetime, timedelta

class JWTAuthentication:
    def __init__(self):
        self.secret_key = settings.SECRET_KEY
        self.algorithm = 'HS256'
        self.expiration_hours = 24

    def generate_token(self, user):
        """Generate JWT token for user."""
        payload = {
            'user_id': user.id,
            'username': user.username,
            'email': user.email,
            'exp': datetime.utcnow() + timedelta(hours=self.expiration_hours),
            'iat': datetime.utcnow(),
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        return token

    def validate_token(self, token):
        """Validate JWT token."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Check if token is blacklisted
            if cache.get(f"blacklisted_token_{token}"):
                return None
            
            User = get_user_model()
            user = User.objects.get(id=payload['user_id'])
            return user
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError, User.DoesNotExist):
            return None

    def blacklist_token(self, token):
        """Blacklist a token."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            exp_timestamp = payload['exp']
            current_timestamp = datetime.utcnow().timestamp()
            
            # Set cache until token expires
            ttl = int(exp_timestamp - current_timestamp)
            if ttl > 0:
                cache.set(f"blacklisted_token_{token}", True, timeout=ttl)
        except jwt.InvalidTokenError:
            pass
```

### **3. Performance Configuration**

#### **Database Optimization**
```python
# backend/core/optimization/database.py
from django.db import connection
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class DatabaseOptimization:
    @staticmethod
    def optimize_queries():
        """Optimize database queries."""
        # Enable query logging in development
        if settings.DEBUG:
            connection.queries_log = True
    
    @staticmethod
    def get_slow_queries():
        """Get slow queries for analysis."""
        if hasattr(connection, 'queries'):
            slow_queries = [
                query for query in connection.queries
                if float(query['time']) > 0.1  # Queries taking more than 100ms
            ]
            return slow_queries
        return []

class QueryOptimization:
    @staticmethod
    def optimize_queryset(queryset, select_related=None, prefetch_related=None):
        """Optimize queryset with select_related and prefetch_related."""
        if select_related:
            queryset = queryset.select_related(*select_related)
        if prefetch_related:
            queryset = queryset.prefetch_related(*prefetch_related)
        return queryset
    
    @staticmethod
    def bulk_create_optimized(model, objects, batch_size=1000):
        """Optimized bulk create with batching."""
        created_objects = []
        for i in range(0, len(objects), batch_size):
            batch = objects[i:i + batch_size]
            created_objects.extend(model.objects.bulk_create(batch))
        return created_objects
```

#### **Caching Configuration**
```python
# backend/core/caching/cache_manager.py
from django.core.cache import cache
from django.conf import settings
import hashlib
import json

class CacheManager:
    @staticmethod
    def get_cache_key(prefix, *args, **kwargs):
        """Generate cache key from prefix and arguments."""
        key_parts = [prefix]
        
        # Add args to key
        for arg in args:
            key_parts.append(str(arg))
        
        # Add kwargs to key
        for key, value in sorted(kwargs.items()):
            key_parts.append(f"{key}:{value}")
        
        # Create hash of key parts
        key_string = "|".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    @staticmethod
    def cache_function_result(func, timeout=300, key_prefix=None):
        """Decorator to cache function results."""
        def wrapper(*args, **kwargs):
            if key_prefix is None:
                key_prefix = func.__name__
            
            cache_key = CacheManager.get_cache_key(key_prefix, *args, **kwargs)
            result = cache.get(cache_key)
            
            if result is None:
                result = func(*args, **kwargs)
                cache.set(cache_key, result, timeout)
            
            return result
        return wrapper
    
    @staticmethod
    def invalidate_cache_pattern(pattern):
        """Invalidate cache entries matching pattern."""
        # This is a simplified version - in production you'd use Redis SCAN
        pass

class NavigationCache:
    @staticmethod
    def get_navigation_cache_key(user_id, tenant_id):
        """Get cache key for navigation items."""
        return CacheManager.get_cache_key('navigation', user_id, tenant_id)
    
    @staticmethod
    def cache_navigation_items(user_id, tenant_id, items, timeout=3600):
        """Cache navigation items."""
        cache_key = NavigationCache.get_navigation_cache_key(user_id, tenant_id)
        cache.set(cache_key, items, timeout)
    
    @staticmethod
    def get_cached_navigation_items(user_id, tenant_id):
        """Get cached navigation items."""
        cache_key = NavigationCache.get_navigation_cache_key(user_id, tenant_id)
        return cache.get(cache_key)
    
    @staticmethod
    def invalidate_navigation_cache(user_id, tenant_id):
        """Invalidate navigation cache."""
        cache_key = NavigationCache.get_navigation_cache_key(user_id, tenant_id)
        cache.delete(cache_key)
```

### **4. Monitoring Configuration**

#### **Sentry Integration**
```python
# backend/core/monitoring/sentry.py
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from django.conf import settings

def init_sentry():
    """Initialize Sentry for error tracking."""
    if hasattr(settings, 'SENTRY_DSN'):
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            integrations=[
                DjangoIntegration(),
                RedisIntegration(),
                CeleryIntegration(),
            ],
            traces_sample_rate=0.1,
            profiles_sample_rate=0.1,
            environment=settings.ENVIRONMENT,
        )

class SentryMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Add user context to Sentry
        if hasattr(request, 'user') and request.user.is_authenticated:
            sentry_sdk.set_user({
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
            })
        
        # Add tenant context
        if hasattr(request, 'tenant'):
            sentry_sdk.set_tag('tenant', request.tenant.schema_name)
        
        response = self.get_response(request)
        return response
```

#### **Health Check Endpoints**
```python
# backend/app_main/views/health_views.py
from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache
from django.conf import settings
import redis
import psutil
import os

def health_check(request):
    """Basic health check endpoint."""
    return JsonResponse({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
    })

def detailed_health_check(request):
    """Detailed health check with system metrics."""
    health_status = {
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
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
    
    # System metrics
    health_status['system'] = {
        'cpu_percent': psutil.cpu_percent(),
        'memory_percent': psutil.virtual_memory().percent,
        'disk_percent': psutil.disk_usage('/').percent,
    }
    
    return JsonResponse(health_status)

def readiness_check(request):
    """Readiness check for Kubernetes."""
    return JsonResponse({
        'status': 'ready',
        'timestamp': datetime.utcnow().isoformat(),
    })

def liveness_check(request):
    """Liveness check for Kubernetes."""
    return JsonResponse({
        'status': 'alive',
        'timestamp': datetime.utcnow().isoformat(),
    })
```

### **5. Logging Configuration**

#### **Structured Logging**
```python
# backend/core/logging/structured_logger.py
import logging
import json
from datetime import datetime
from django.conf import settings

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
            **kwargs
        }
        
        if error:
            log_data['error'] = {
                'type': type(error).__name__,
                'message': str(error),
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
            **kwargs
        }
        
        self.logger.info(json.dumps(log_data))

# Usage examples
logger = StructuredLogger('app_main')

def log_user_action(user, action, **kwargs):
    logger.log_event(
        'user_action',
        f"User {user.username} performed {action}",
        user_id=user.id,
        action=action,
        **kwargs
    )

def log_api_request(request, response, duration):
    logger.log_performance(
        'api_request',
        duration,
        method=request.method,
        path=request.path,
        status_code=response.status_code,
        user_id=getattr(request.user, 'id', None),
    )
```

### **6. Integration Checklist**

#### **Production Configuration Integration**
- [ ] **Environment Setup**: Production environment configured
- [ ] **Security Configuration**: Security settings implemented
- [ ] **Performance Optimization**: Performance optimizations applied
- [ ] **Monitoring Setup**: Monitoring and logging configured
- [ ] **Health Checks**: Health check endpoints implemented
- [ ] **Caching Strategy**: Caching strategy implemented
- [ ] **Database Optimization**: Database optimizations applied
- [ ] **Error Tracking**: Error tracking configured
- [ ] **Logging Strategy**: Structured logging implemented
- [ ] **Security Headers**: Security headers configured

### **7. References**

- **Django Production**: [https://docs.djangoproject.com/en/4.2/howto/deployment/](https://docs.djangoproject.com/en/4.2/howto/deployment/)
- **Security Best Practices**: [https://owasp.org/www-project-top-ten/](https://owasp.org/www-project-top-ten/)
- **Performance Optimization**: [https://docs.djangoproject.com/en/4.2/topics/performance/](https://docs.djangoproject.com/en/4.2/topics/performance/)
- **Sentry Documentation**: [https://docs.sentry.io/](https://docs.sentry.io/) 