# Environment Configuration Guide
## Complete Environment Setup for Multi-Tenant SaaS Implementation

### Overview

This document provides a comprehensive environment configuration guide for implementing the multi-tenant SaaS application from Phase 1 to Phase 10. It defines environment setup, configuration management, and deployment strategies.

**📚 Related Documentation:**
- `IMPLEMENTATION_DEPENDENCIES_MAP.md` - Implementation dependencies
- `CODING_STANDARDS_PATTERNS.md` - Coding standards and patterns
- `DATABASE_MIGRATION_SEQUENCES.md` - Database migration sequences

## **📋 STANDARDIZED ENVIRONMENT CONFIGURATION**

### **⚠️ CRITICAL: This is the ONLY environment configuration to use**

**Source of Truth**: This document contains the ONLY valid environment configurations for the entire project. All other documents should reference these configurations.

### **🎯 Environment Philosophy**

#### **Why Environment Configuration Matters**
1. **Consistency**: Uniform environments across development stages
2. **Security**: Proper secret management and access control
3. **Scalability**: Environment-specific optimizations
4. **Debugging**: Clear environment identification
5. **Deployment**: Smooth transitions between environments

#### **Environment Types**
- **Development**: Local development environment
- **Staging**: Pre-production testing environment
- **Production**: Live application environment
- **Testing**: Automated testing environment

### **🔧 Standard Environment Setup**

#### **1. Environment Variables (.env files)**
```bash
# .env.development
DEBUG=True
SECRET_KEY=your-development-secret-key
DATABASE_URL=postgresql://user:password@localhost:5432/saas_dev
REDIS_URL=redis://localhost:6379/0
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
ALLOWED_HOSTS=localhost,127.0.0.1
```

```bash
# .env.staging
DEBUG=False
SECRET_KEY=your-staging-secret-key
DATABASE_URL=postgresql://user:password@staging-db:5432/saas_staging
REDIS_URL=redis://staging-redis:6379/0
CORS_ALLOWED_ORIGINS=https://staging.yourapp.com
ALLOWED_HOSTS=staging.yourapp.com
```

```bash
# .env.production
DEBUG=False
SECRET_KEY=your-production-secret-key
DATABASE_URL=postgresql://user:password@prod-db:5432/saas_prod
REDIS_URL=redis://prod-redis:6379/0
CORS_ALLOWED_ORIGINS=https://yourapp.com
ALLOWED_HOSTS=yourapp.com
```

#### **2. Django Settings Structure**
```python
# backend/core/settings/base.py
import os
from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Core Settings
SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost').split(',')

# Application Definition
INSTALLED_APPS = [
    'django_tenants',  # Must be first
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'tenants',
    'superadmin',
]

# Middleware
MIDDLEWARE = [
    'django_tenants.middleware.main.TenantMainMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Database Configuration
DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': config('DB_NAME', default='saas_db'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default=''),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
    }
}

# Static Files
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# CORS Settings
CORS_ALLOWED_ORIGINS = config(
    'CORS_ALLOWED_ORIGINS',
    default='http://localhost:3000'
).split(',')
```

#### **3. Environment-Specific Settings**
```python
# backend/core/settings/development.py
from .base import *

DEBUG = True
CORS_ALLOW_ALL_ORIGINS = True

# Development-specific settings
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
```

```python
# backend/core/settings/production.py
from .base import *

DEBUG = False
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Production-specific settings
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
```

### **Environment Configuration Rules**

#### **1. Single Source of Truth**
- **ONLY** use configurations from this document
- **NEVER** mix configurations from different documents
- **ALWAYS** reference this document for environment setup

#### **2. Environment Variable Management**
- **ALWAYS** use environment variables for sensitive data
- **NEVER** hardcode secrets in settings files
- **ALWAYS** use different values for different environments

#### **3. Database Configuration**
- **ALWAYS** use PostgreSQL for production
- **ALWAYS** configure connection pooling
- **ALWAYS** set up proper backup procedures

#### **4. Security Configuration**
- **ALWAYS** use HTTPS in production
- **ALWAYS** configure proper CORS settings
- **ALWAYS** set up security headers

---

## **📋 PHASE-BY-PHASE ENVIRONMENT SETUP**

### **Phase 1: Development Environment**

#### **1.1 Backend Environment Setup**
**Key Configuration Areas:**
- Django settings configuration
- Database connection setup
- Redis configuration
- Static file handling
- CORS settings

**Essential Backend Configuration:**
```python
# backend/core/settings/base.py
import os
from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY', default='your-secret-key-here')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

INSTALLED_APPS = [
    'django_tenants',  # Must be first
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'tenants',
    'superadmin',
]

MIDDLEWARE = [
    'django_tenants.middleware.main.TenantMainMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': config('DB_NAME', default='saas_db'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default=''),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
    }
}

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

CORS_ALLOWED_ORIGINS = config(
    'CORS_ALLOWED_ORIGINS',
    default='http://localhost:3000,http://127.0.0.1:3000'
).split(',')
```

#### **1.2 Frontend Environment Setup**
**Key Configuration Areas:**
- Next.js configuration
- API endpoint configuration
- Environment variables
- Build optimization

**Essential Frontend Configuration:**
```typescript
// frontend/next.config.js
/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  swcMinify: true,
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
    NEXT_PUBLIC_APP_NAME: process.env.NEXT_PUBLIC_APP_NAME,
  },
  images: {
    domains: ['localhost', '127.0.0.1'],
  },
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${process.env.NEXT_PUBLIC_API_URL}/api/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
```

#### **1.3 Environment Variables**
**Key Environment Variables:**
- Database credentials
- API endpoints
- Secret keys
- Feature flags

**Essential Environment Files:**
```bash
# backend/.env
SECRET_KEY=your-secret-key-here
DEBUG=True
DB_NAME=saas_db
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
REDIS_URL=redis://localhost:6379
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000/api
NEXT_PUBLIC_APP_NAME=Multi-Tenant SaaS
NEXT_PUBLIC_ENVIRONMENT=development
```

### **Phase 2: Database Environment**

#### **2.1 PostgreSQL Configuration**
**Key Configuration Areas:**
- Database connection pooling
- Performance optimization
- Backup configuration
- Replication setup

**Essential Database Configuration:**
```python
# backend/core/settings/base.py
DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': config('DB_NAME', default='saas_db'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default=''),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
        'OPTIONS': {
            'CONN_MAX_AGE': 600,
            'CONN_HEALTH_CHECKS': True,
        },
        'TEST': {
            'NAME': 'test_saas_db',
        },
    }
}

# Redis configuration
REDIS_URL = config('REDIS_URL', default='redis://localhost:6379')
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
    },
}
```

#### **2.2 Database Migration Environment**
**Key Configuration Areas:**
- Migration strategy
- Data seeding
- Rollback procedures
- Environment-specific data

**Essential Migration Configuration:**
```python
# backend/core/settings/base.py
MIGRATION_MODULES = {
    'tenants': 'tenants.migrations',
    'superadmin': 'superadmin.migrations',
}

# Custom management commands
MANAGEMENT_COMMANDS = {
    'create_tenant': 'tenants.management.commands.create_tenant',
    'create_superadmin': 'superadmin.management.commands.create_superadmin',
}
```

### **Phase 3: Authentication Environment**

#### **3.1 Authentication Configuration**
**Key Configuration Areas:**
- JWT token configuration
- Session management
- Password policies
- MFA setup

**Essential Auth Configuration:**
```python
# backend/core/settings/base.py
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# Session configuration
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'
SESSION_COOKIE_AGE = 3600  # 1 hour
SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=False, cast=bool)

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 8,
        },
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]
```

#### **3.2 Security Configuration**
**Key Configuration Areas:**
- Security headers
- CSRF protection
- Rate limiting
- Input validation

**Essential Security Configuration:**
```python
# backend/core/settings/base.py
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Rate limiting
RATELIMIT_ENABLE = True
RATELIMIT_USE_CACHE = 'default'

# CORS configuration
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]
```

### **Phase 4: Multi-Tenant Environment**

#### **4.1 Tenant Configuration**
**Key Configuration Areas:**
- Tenant middleware setup
- Domain resolution
- Tenant isolation
- Shared vs tenant-specific settings

**Essential Tenant Configuration:**
```python
# backend/core/settings/base.py
TENANT_MODEL = 'tenants.Client'
TENANT_DOMAIN_MODEL = 'tenants.Domain'

# Tenant middleware
MIDDLEWARE = [
    'django_tenants.middleware.main.TenantMainMiddleware',
    # ... other middleware
]

# Tenant-specific settings
TENANT_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'tenants',
]

SHARED_APPS = [
    'django_tenants',
    'django.contrib.admin',
    'superadmin',
]

# Tenant database configuration
DATABASE_ROUTERS = (
    'django_tenants.routers.TenantSyncRouter',
)
```

#### **4.2 Domain Configuration**
**Key Configuration Areas:**
- Domain mapping
- SSL certificate management
- Load balancer configuration
- CDN setup

**Essential Domain Configuration:**
```python
# backend/core/settings/base.py
# Domain configuration
TENANT_DOMAINS = {
    'localhost': 'public',
    '127.0.0.1': 'public',
}

# SSL configuration
SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=False, cast=bool)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Static files for tenants
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

# Media files configuration
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

### **Phase 5: Production Environment**

#### **5.1 Production Settings**
**Key Configuration Areas:**
- Performance optimization
- Security hardening
- Monitoring setup
- Logging configuration

**Essential Production Configuration:**
```python
# backend/core/settings/production.py
from .base import *

DEBUG = False
ALLOWED_HOSTS = config('ALLOWED_HOSTS').split(',')

# Security settings
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Database optimization
DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT'),
        'OPTIONS': {
            'CONN_MAX_AGE': 600,
            'CONN_HEALTH_CHECKS': True,
        },
    }
}

# Cache configuration
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': config('REDIS_URL'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'CONNECTION_POOL_KWARGS': {
                'max_connections': 50,
            },
        },
    },
}

# Logging configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'django.log',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}
```

#### **5.2 Performance Configuration**
**Key Configuration Areas:**
- Database connection pooling
- Static file serving
- Caching strategies
- Background task configuration

**Essential Performance Configuration:**
```python
# backend/core/settings/production.py
# Static files
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.ManifestStaticFilesStorage'

# Celery configuration
CELERY_BROKER_URL = config('REDIS_URL')
CELERY_RESULT_BACKEND = config('REDIS_URL')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'

# Email configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = config('EMAIL_HOST')
EMAIL_PORT = config('EMAIL_PORT', cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL')
```

### **Phase 6+: Advanced Environment**

#### **6.1 Monitoring Configuration**
**Key Configuration Areas:**
- Application performance monitoring
- Error tracking
- Health checks
- Metrics collection

**Essential Monitoring Configuration:**
```python
# backend/core/settings/production.py
# Monitoring configuration
MONITORING_ENABLED = config('MONITORING_ENABLED', default=True, cast=bool)

# Health check endpoints
HEALTH_CHECK = {
    'DISK_USAGE_MAX': 90,  # percentage
    'MEMORY_MIN': 100,     # MB
}

# Error tracking
SENTRY_DSN = config('SENTRY_DSN', default=None)
if SENTRY_DSN:
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration
    
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration()],
        traces_sample_rate=1.0,
        send_default_pii=True,
    )
```

#### **6.2 Auto-Scaling Configuration**
**Key Configuration Areas:**
- Horizontal pod autoscaling
- Vertical pod autoscaling
- Custom metrics
- Resource limits

**Essential Auto-Scaling Configuration:**
```yaml
# k8s/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: django-backend-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: django-backend
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

---

## **🔧 ENVIRONMENT VALIDATION**

### **Pre-Environment Checks**
```bash
# Check environment variables
python manage.py check --deploy

# Validate database connection
python manage.py dbshell

# Test Redis connection
python -c "import redis; r = redis.Redis(); r.ping()"

# Check static files
python manage.py collectstatic --dry-run
```

### **Post-Environment Validation**
```bash
# Run environment tests
python manage.py test --settings=core.settings.testing

# Check environment health
curl http://localhost:8000/health/

# Validate environment variables
python manage.py shell -c "from django.conf import settings; print('Environment OK')"
```

### **Environment Best Practices**

#### **Configuration Management**
- Use environment variables for sensitive data
- Keep configuration files in version control
- Use different settings for different environments
- Validate configuration on startup

#### **Security**
- Never commit secrets to version control
- Use secure secret management
- Implement proper access controls
- Regular security audits

#### **Performance**
- Optimize database connections
- Use appropriate caching strategies
- Monitor resource usage
- Implement proper logging

This environment configuration guide ensures proper setup and management across all development phases. 