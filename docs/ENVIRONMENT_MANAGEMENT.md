# Environment Management System
## Complete Environment Management for Multi-Tenant SaaS

### Overview

This document provides the complete environment management system for the multi-tenant SaaS application.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order guide
- `CI_CD_PIPELINE_IMPLEMENTATION.md` - CI/CD pipeline implementation
- `PRODUCTION_DEPLOYMENT_GUIDE.md` - Production deployment guide
- `MONITORING_OBSERVABILITY_SETUP.md` - Monitoring setup
- `ENTERPRISE_SECURITY_SYSTEM.md` - Security system implementation

### **🌍 Environment Architecture**

#### **Core Components**
1. **Environment Configuration** - Environment-specific settings
2. **Secret Management** - Secure credential handling
3. **Configuration Management** - Dynamic configuration updates
4. **Environment Isolation** - Multi-environment separation
5. **Deployment Management** - Environment-specific deployments
6. **Health Monitoring** - Environment health tracking

#### **Implementation Strategy**
```yaml
# k8s/environments/namespace-config.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: development
  labels:
    environment: development
    tier: non-production

---
apiVersion: v1
kind: Namespace
metadata:
  name: staging
  labels:
    environment: staging
    tier: non-production

---
apiVersion: v1
kind: Namespace
metadata:
  name: production
  labels:
    environment: production
    tier: production

---
apiVersion: v1
kind: ConfigMap
metadata:
  name: environment-config
  namespace: development
data:
  DJANGO_SETTINGS_MODULE: "core.settings.development"
  DEBUG: "True"
  ALLOWED_HOSTS: "localhost,127.0.0.1"
  DATABASE_URL: "postgresql://dev_user:dev_pass@dev-db:5432/dev_db"
  REDIS_URL: "redis://dev-redis:6379/0"
  LOG_LEVEL: "DEBUG"

---
apiVersion: v1
kind: ConfigMap
metadata:
  name: environment-config
  namespace: staging
data:
  DJANGO_SETTINGS_MODULE: "core.settings.staging"
  DEBUG: "False"
  ALLOWED_HOSTS: "staging.example.com"
  DATABASE_URL: "postgresql://staging_user:staging_pass@staging-db:5432/staging_db"
  REDIS_URL: "redis://staging-redis:6379/0"
  LOG_LEVEL: "INFO"

---
apiVersion: v1
kind: ConfigMap
metadata:
  name: environment-config
  namespace: production
data:
  DJANGO_SETTINGS_MODULE: "core.settings.production"
  DEBUG: "False"
  ALLOWED_HOSTS: "example.com,www.example.com"
  DATABASE_URL: "postgresql://prod_user:prod_pass@prod-db:5432/prod_db"
  REDIS_URL: "redis://prod-redis:6379/0"
  LOG_LEVEL: "WARNING"
```

### **🔧 Environment Configuration Management**

#### **Configuration Service**
```python
# backend/core/environment.py
import os
from django.conf import settings
from django.core.cache import cache
import json

class EnvironmentManager:
    @staticmethod
    def get_environment_config():
        """Get current environment configuration."""
        env = os.getenv('ENVIRONMENT', 'development')
        
        configs = {
            'development': {
                'debug': True,
                'allowed_hosts': ['localhost', '127.0.0.1'],
                'database': {
                    'name': 'dev_db',
                    'user': 'dev_user',
                    'password': 'dev_pass',
                    'host': 'localhost',
                    'port': '5432'
                },
                'redis': {
                    'host': 'localhost',
                    'port': '6379',
                    'db': '0'
                },
                'logging': {
                    'level': 'DEBUG',
                    'handlers': ['console', 'file']
                }
            },
            'staging': {
                'debug': False,
                'allowed_hosts': ['staging.example.com'],
                'database': {
                    'name': 'staging_db',
                    'user': 'staging_user',
                    'password': 'staging_pass',
                    'host': 'staging-db',
                    'port': '5432'
                },
                'redis': {
                    'host': 'staging-redis',
                    'port': '6379',
                    'db': '0'
                },
                'logging': {
                    'level': 'INFO',
                    'handlers': ['file', 'syslog']
                }
            },
            'production': {
                'debug': False,
                'allowed_hosts': ['example.com', 'www.example.com'],
                'database': {
                    'name': 'prod_db',
                    'user': 'prod_user',
                    'password': 'prod_pass',
                    'host': 'prod-db',
                    'port': '5432'
                },
                'redis': {
                    'host': 'prod-redis',
                    'port': '6379',
                    'db': '0'
                },
                'logging': {
                    'level': 'WARNING',
                    'handlers': ['file', 'syslog', 'sentry']
                }
            }
        }
        
        return configs.get(env, configs['development'])
    
    @staticmethod
    def update_environment_config(updates):
        """Update environment configuration."""
        cache_key = 'environment_config'
        current_config = cache.get(cache_key, EnvironmentManager.get_environment_config())
        
        # Merge updates
        updated_config = {**current_config, **updates}
        
        # Cache updated config
        cache.set(cache_key, updated_config, timeout=3600)
        
        return updated_config
    
    @staticmethod
    def validate_environment():
        """Validate current environment configuration."""
        config = EnvironmentManager.get_environment_config()
        errors = []
        
        # Check required settings
        required_settings = ['database', 'redis', 'logging']
        for setting in required_settings:
            if setting not in config:
                errors.append(f"Missing required setting: {setting}")
        
        # Check database connection
        try:
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception as e:
            errors.append(f"Database connection failed: {e}")
        
        # Check Redis connection
        try:
            from django.core.cache import cache
            cache.set('health_check', 'ok', 10)
            if cache.get('health_check') != 'ok':
                errors.append("Redis connection failed")
        except Exception as e:
            errors.append(f"Redis connection failed: {e}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'config': config
        }
```

### **🔐 Secret Management**

#### **Secret Management Service**
```python
# backend/core/secrets.py
import boto3
import json
from django.conf import settings
from django.core.cache import cache
import base64

class SecretManager:
    def __init__(self):
        self.secrets_client = boto3.client('secretsmanager')
        self.cache_timeout = 3600  # 1 hour
    
    def get_secret(self, secret_name):
        """Get secret from AWS Secrets Manager."""
        cache_key = f'secret:{secret_name}'
        cached_secret = cache.get(cache_key)
        
        if cached_secret:
            return cached_secret
        
        try:
            response = self.secrets_client.get_secret_value(
                SecretId=secret_name
            )
            
            if 'SecretString' in response:
                secret = json.loads(response['SecretString'])
            else:
                secret = json.loads(base64.b64decode(response['SecretBinary']))
            
            # Cache secret
            cache.set(cache_key, secret, timeout=self.cache_timeout)
            
            return secret
            
        except Exception as e:
            return {'error': str(e)}
    
    def create_secret(self, secret_name, secret_value):
        """Create new secret in AWS Secrets Manager."""
        try:
            response = self.secrets_client.create_secret(
                Name=secret_name,
                SecretString=json.dumps(secret_value)
            )
            
            return {
                'success': True,
                'arn': response['ARN']
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def update_secret(self, secret_name, secret_value):
        """Update existing secret."""
        try:
            response = self.secrets_client.update_secret(
                SecretId=secret_name,
                SecretString=json.dumps(secret_value)
            )
            
            # Clear cache
            cache_key = f'secret:{secret_name}'
            cache.delete(cache_key)
            
            return {
                'success': True,
                'arn': response['ARN']
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_database_credentials(self):
        """Get database credentials for current environment."""
        env = os.getenv('ENVIRONMENT', 'development')
        secret_name = f'saas-db-credentials-{env}'
        
        return self.get_secret(secret_name)
    
    def get_redis_credentials(self):
        """Get Redis credentials for current environment."""
        env = os.getenv('ENVIRONMENT', 'development')
        secret_name = f'saas-redis-credentials-{env}'
        
        return self.get_secret(secret_name)
```

### **🚀 Environment Deployment Management**

#### **Deployment Service**
```python
# backend/core/deployment.py
import subprocess
import yaml
from django.utils import timezone
import json

class DeploymentManager:
    @staticmethod
    def deploy_to_environment(environment, image_tag):
        """Deploy application to specific environment."""
        try:
            # Update deployment configuration
            deployment_config = {
                'environment': environment,
                'image_tag': image_tag,
                'deployed_at': timezone.now().isoformat(),
                'status': 'deploying'
            }
            
            # Apply Kubernetes deployment
            subprocess.run([
                'kubectl', 'set', 'image',
                f'deployment/saas-app-{environment}',
                f'saas-app={image_tag}',
                f'--namespace={environment}'
            ], check=True)
            
            # Wait for deployment to complete
            subprocess.run([
                'kubectl', 'rollout', 'status',
                f'deployment/saas-app-{environment}',
                f'--namespace={environment}',
                '--timeout=300s'
            ], check=True)
            
            deployment_config['status'] = 'success'
            
            return deployment_config
            
        except subprocess.CalledProcessError as e:
            deployment_config['status'] = 'failed'
            deployment_config['error'] = str(e)
            
            return deployment_config
    
    @staticmethod
    def rollback_deployment(environment):
        """Rollback deployment to previous version."""
        try:
            subprocess.run([
                'kubectl', 'rollout', 'undo',
                f'deployment/saas-app-{environment}',
                f'--namespace={environment}'
            ], check=True)
            
            return {
                'success': True,
                'environment': environment,
                'action': 'rollback',
                'timestamp': timezone.now().isoformat()
            }
            
        except subprocess.CalledProcessError as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def get_deployment_status(environment):
        """Get deployment status for environment."""
        try:
            result = subprocess.run([
                'kubectl', 'get', 'deployment',
                f'saas-app-{environment}',
                f'--namespace={environment}',
                '-o', 'json'
            ], capture_output=True, text=True, check=True)
            
            deployment_info = json.loads(result.stdout)
            
            return {
                'environment': environment,
                'replicas': deployment_info['spec']['replicas'],
                'available_replicas': deployment_info['status']['availableReplicas'],
                'updated_replicas': deployment_info['status']['updatedReplicas'],
                'image': deployment_info['spec']['template']['spec']['containers'][0]['image'],
                'status': 'healthy' if deployment_info['status']['availableReplicas'] == deployment_info['spec']['replicas'] else 'unhealthy'
            }
            
        except subprocess.CalledProcessError as e:
            return {
                'environment': environment,
                'error': str(e),
                'status': 'error'
            }
```

### **📊 Environment Health Monitoring**

#### **Health Monitoring Service**
```python
# backend/core/health_monitor.py
import requests
import subprocess
from django.utils import timezone
from django.core.cache import cache

class EnvironmentHealthMonitor:
    @staticmethod
    def check_environment_health(environment):
        """Check health of specific environment."""
        health_status = {
            'environment': environment,
            'timestamp': timezone.now().isoformat(),
            'overall_status': 'healthy',
            'checks': {}
        }
        
        # Check application pods
        try:
            result = subprocess.run([
                'kubectl', 'get', 'pods',
                f'--namespace={environment}',
                '-l', 'app=saas-app',
                '-o', 'json'
            ], capture_output=True, text=True, check=True)
            
            pods_info = json.loads(result.stdout)
            running_pods = sum(1 for pod in pods_info['items'] if pod['status']['phase'] == 'Running')
            total_pods = len(pods_info['items'])
            
            health_status['checks']['pods'] = {
                'status': 'healthy' if running_pods == total_pods else 'unhealthy',
                'running': running_pods,
                'total': total_pods
            }
            
        except Exception as e:
            health_status['checks']['pods'] = {
                'status': 'error',
                'error': str(e)
            }
        
        # Check application endpoints
        try:
            if environment == 'development':
                base_url = 'http://localhost:8000'
            elif environment == 'staging':
                base_url = 'https://staging.example.com'
            else:
                base_url = 'https://example.com'
            
            response = requests.get(f'{base_url}/health/', timeout=10)
            health_status['checks']['application'] = {
                'status': 'healthy' if response.status_code == 200 else 'unhealthy',
                'response_time': response.elapsed.total_seconds(),
                'status_code': response.status_code
            }
            
        except Exception as e:
            health_status['checks']['application'] = {
                'status': 'error',
                'error': str(e)
            }
        
        # Check database connectivity
        try:
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            health_status['checks']['database'] = {
                'status': 'healthy',
                'response_time': 0.001  # Placeholder
            }
        except Exception as e:
            health_status['checks']['database'] = {
                'status': 'error',
                'error': str(e)
            }
        
        # Determine overall status
        unhealthy_checks = [
            check for check in health_status['checks'].values()
            if check['status'] in ['unhealthy', 'error']
        ]
        
        if unhealthy_checks:
            health_status['overall_status'] = 'unhealthy'
            health_status['unhealthy_checks'] = len(unhealthy_checks)
        
        return health_status
    
    @staticmethod
    def get_all_environments_health():
        """Get health status for all environments."""
        environments = ['development', 'staging', 'production']
        health_statuses = {}
        
        for env in environments:
            health_statuses[env] = EnvironmentHealthMonitor.check_environment_health(env)
        
        return health_statuses
```

### **🔗 Cross-Reference Updates**

This document is referenced by:
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order guide
- `CI_CD_PIPELINE_IMPLEMENTATION.md` - CI/CD pipeline
- `PRODUCTION_DEPLOYMENT_GUIDE.md` - Production deployment
- `MONITORING_OBSERVABILITY_SETUP.md` - Monitoring setup
- `ENTERPRISE_SECURITY_SYSTEM.md` - Security system

### **📋 Implementation Checklist**

#### **Environment Management Implementation**
- [ ] Implement environment configuration
- [ ] Set up secret management
- [ ] Create configuration management
- [ ] Add environment isolation
- [ ] Implement deployment management
- [ ] Set up health monitoring
- [ ] Add environment validation
- [ ] Create environment dashboard
- [ ] Implement configuration updates
- [ ] Add environment testing

#### **Testing Requirements**
- [ ] Environment configuration tests
- [ ] Secret management tests
- [ ] Configuration validation tests
- [ ] Environment isolation tests
- [ ] Deployment management tests
- [ ] Health monitoring tests
- [ ] Environment validation tests
- [ ] Configuration update tests

### **🎯 Success Criteria**

#### **Environment Management Requirements**
- [ ] Environment configuration operational
- [ ] Secret management functional
- [ ] Configuration management active
- [ ] Environment isolation working
- [ ] Deployment management operational
- [ ] Health monitoring comprehensive
- [ ] Environment validation working
- [ ] Environment dashboard complete
- [ ] Configuration updates functional
- [ ] Environment testing comprehensive

This environment management system provides comprehensive environment management capabilities for the multi-tenant SaaS application, ensuring proper environment isolation, configuration management, and deployment control. 