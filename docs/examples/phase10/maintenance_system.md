# Maintenance System Implementation
## Phase 10: Complete Maintenance System Setup

### Overview

This document provides the complete maintenance system implementation for the multi-tenant SaaS application, including automated maintenance tasks, monitoring, and operational procedures.

### **1. Automated Maintenance Tasks**

#### **Database Maintenance**
```python
# backend/app_main/maintenance/database_maintenance.py
import logging
from django.core.management.base import BaseCommand
from django.db import connection
from django.conf import settings
from datetime import datetime, timedelta
import psutil

logger = logging.getLogger(__name__)

class DatabaseMaintenance:
    """Database maintenance operations."""
    
    def __init__(self):
        self.connection = connection
    
    def vacuum_database(self):
        """Perform VACUUM operation on database."""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("VACUUM ANALYZE;")
                logger.info("Database VACUUM completed successfully")
        except Exception as e:
            logger.error(f"Database VACUUM failed: {e}")
            raise
    
    def reindex_database(self):
        """Reindex database tables."""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("REINDEX DATABASE saas_production;")
                logger.info("Database reindex completed successfully")
        except Exception as e:
            logger.error(f"Database reindex failed: {e}")
            raise
    
    def update_statistics(self):
        """Update database statistics."""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("ANALYZE;")
                logger.info("Database statistics updated successfully")
        except Exception as e:
            logger.error(f"Database statistics update failed: {e}")
            raise
    
    def cleanup_old_data(self):
        """Clean up old data based on retention policies."""
        try:
            # Clean up old audit logs (older than 1 year)
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM audit_logs 
                    WHERE created_at < NOW() - INTERVAL '1 year';
                """)
                
            # Clean up old sessions (older than 30 days)
            with self.connection.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM django_session 
                    WHERE expire_date < NOW();
                """)
                
            logger.info("Old data cleanup completed successfully")
        except Exception as e:
            logger.error(f"Old data cleanup failed: {e}")
            raise
    
    def check_database_health(self):
        """Check database health and performance."""
        try:
            with self.connection.cursor() as cursor:
                # Check active connections
                cursor.execute("SELECT count(*) FROM pg_stat_activity;")
                active_connections = cursor.fetchone()[0]
                
                # Check database size
                cursor.execute("""
                    SELECT pg_size_pretty(pg_database_size('saas_production'));
                """)
                db_size = cursor.fetchone()[0]
                
                # Check slow queries
                cursor.execute("""
                    SELECT query, mean_time 
                    FROM pg_stat_statements 
                    ORDER BY mean_time DESC 
                    LIMIT 10;
                """)
                slow_queries = cursor.fetchall()
                
                logger.info(f"Database health check - Active connections: {active_connections}, Size: {db_size}")
                
                return {
                    'active_connections': active_connections,
                    'database_size': db_size,
                    'slow_queries': slow_queries
                }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            raise

class CacheMaintenance:
    """Cache maintenance operations."""
    
    def __init__(self):
        from django.core.cache import cache
        self.cache = cache
    
    def clear_expired_keys(self):
        """Clear expired cache keys."""
        try:
            # This is a simplified version - Redis handles expiration automatically
            logger.info("Cache expiration check completed")
        except Exception as e:
            logger.error(f"Cache maintenance failed: {e}")
            raise
    
    def optimize_cache(self):
        """Optimize cache performance."""
        try:
            # Redis optimization commands
            import redis
            r = redis.from_url(settings.REDIS_URL)
            r.memory_purge()
            logger.info("Cache optimization completed")
        except Exception as e:
            logger.error(f"Cache optimization failed: {e}")
            raise
    
    def check_cache_health(self):
        """Check cache health and performance."""
        try:
            import redis
            r = redis.from_url(settings.REDIS_URL)
            
            # Get cache info
            info = r.info()
            
            # Check memory usage
            memory_usage = info.get('used_memory_human', 'Unknown')
            memory_peak = info.get('used_memory_peak_human', 'Unknown')
            
            # Check hit rate
            keyspace_hits = info.get('keyspace_hits', 0)
            keyspace_misses = info.get('keyspace_misses', 0)
            
            if keyspace_hits + keyspace_misses > 0:
                hit_rate = keyspace_hits / (keyspace_hits + keyspace_misses) * 100
            else:
                hit_rate = 0
            
            logger.info(f"Cache health - Memory: {memory_usage}, Hit rate: {hit_rate:.2f}%")
            
            return {
                'memory_usage': memory_usage,
                'memory_peak': memory_peak,
                'hit_rate': hit_rate,
                'keyspace_hits': keyspace_hits,
                'keyspace_misses': keyspace_misses
            }
        except Exception as e:
            logger.error(f"Cache health check failed: {e}")
            raise

class LogMaintenance:
    """Log maintenance operations."""
    
    def __init__(self):
        self.log_dir = settings.LOG_DIR
    
    def rotate_logs(self):
        """Rotate log files."""
        try:
            import os
            from datetime import datetime
            
            # Rotate log files older than 7 days
            cutoff_date = datetime.now() - timedelta(days=7)
            
            for filename in os.listdir(self.log_dir):
                if filename.endswith('.log'):
                    filepath = os.path.join(self.log_dir, filename)
                    file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                    
                    if file_time < cutoff_date:
                        # Compress old log files
                        import gzip
                        with open(filepath, 'rb') as f_in:
                            with gzip.open(f'{filepath}.gz', 'wb') as f_out:
                                f_out.writelines(f_in)
                        
                        # Remove original file
                        os.remove(filepath)
                        logger.info(f"Rotated log file: {filename}")
            
            logger.info("Log rotation completed successfully")
        except Exception as e:
            logger.error(f"Log rotation failed: {e}")
            raise
    
    def cleanup_old_logs(self):
        """Clean up old log files."""
        try:
            import os
            from datetime import datetime
            
            # Remove log files older than 30 days
            cutoff_date = datetime.now() - timedelta(days=30)
            
            for filename in os.listdir(self.log_dir):
                if filename.endswith('.log.gz'):
                    filepath = os.path.join(self.log_dir, filename)
                    file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                    
                    if file_time < cutoff_date:
                        os.remove(filepath)
                        logger.info(f"Removed old log file: {filename}")
            
            logger.info("Old log cleanup completed successfully")
        except Exception as e:
            logger.error(f"Old log cleanup failed: {e}")
            raise

class SystemMaintenance:
    """System maintenance operations."""
    
    def __init__(self):
        pass
    
    def check_system_resources(self):
        """Check system resource usage."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            
            # Network usage
            network = psutil.net_io_counters()
            
            logger.info(f"System resources - CPU: {cpu_percent}%, Memory: {memory_percent}%, Disk: {disk_percent}%")
            
            return {
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent,
                'disk_percent': disk_percent,
                'network_bytes_sent': network.bytes_sent,
                'network_bytes_recv': network.bytes_recv
            }
        except Exception as e:
            logger.error(f"System resource check failed: {e}")
            raise
    
    def check_disk_space(self):
        """Check available disk space."""
        try:
            disk = psutil.disk_usage('/')
            free_gb = disk.free / (1024**3)
            
            if free_gb < 10:  # Less than 10GB free
                logger.warning(f"Low disk space: {free_gb:.2f}GB free")
                return False
            else:
                logger.info(f"Disk space OK: {free_gb:.2f}GB free")
                return True
        except Exception as e:
            logger.error(f"Disk space check failed: {e}")
            raise

class MaintenanceCommand(BaseCommand):
    """Django management command for maintenance tasks."""
    
    help = 'Perform system maintenance tasks'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--task',
            type=str,
            choices=['database', 'cache', 'logs', 'system', 'all'],
            default='all',
            help='Maintenance task to perform'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Perform dry run without making changes'
        )
    
    def handle(self, *args, **options):
        task = options['task']
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write("DRY RUN MODE - No changes will be made")
        
        if task in ['database', 'all']:
            self.maintain_database(dry_run)
        
        if task in ['cache', 'all']:
            self.maintain_cache(dry_run)
        
        if task in ['logs', 'all']:
            self.maintain_logs(dry_run)
        
        if task in ['system', 'all']:
            self.maintain_system(dry_run)
    
    def maintain_database(self, dry_run):
        """Perform database maintenance."""
        self.stdout.write("Performing database maintenance...")
        
        db_maintenance = DatabaseMaintenance()
        
        if not dry_run:
            try:
                # Check database health
                health = db_maintenance.check_database_health()
                self.stdout.write(f"Database health: {health}")
                
                # Update statistics
                db_maintenance.update_statistics()
                
                # Clean up old data
                db_maintenance.cleanup_old_data()
                
                self.stdout.write(self.style.SUCCESS("Database maintenance completed"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Database maintenance failed: {e}"))
        else:
            self.stdout.write("Would perform database maintenance")
    
    def maintain_cache(self, dry_run):
        """Perform cache maintenance."""
        self.stdout.write("Performing cache maintenance...")
        
        cache_maintenance = CacheMaintenance()
        
        if not dry_run:
            try:
                # Check cache health
                health = cache_maintenance.check_cache_health()
                self.stdout.write(f"Cache health: {health}")
                
                # Optimize cache
                cache_maintenance.optimize_cache()
                
                self.stdout.write(self.style.SUCCESS("Cache maintenance completed"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Cache maintenance failed: {e}"))
        else:
            self.stdout.write("Would perform cache maintenance")
    
    def maintain_logs(self, dry_run):
        """Perform log maintenance."""
        self.stdout.write("Performing log maintenance...")
        
        log_maintenance = LogMaintenance()
        
        if not dry_run:
            try:
                # Rotate logs
                log_maintenance.rotate_logs()
                
                # Clean up old logs
                log_maintenance.cleanup_old_logs()
                
                self.stdout.write(self.style.SUCCESS("Log maintenance completed"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Log maintenance failed: {e}"))
        else:
            self.stdout.write("Would perform log maintenance")
    
    def maintain_system(self, dry_run):
        """Perform system maintenance."""
        self.stdout.write("Performing system maintenance...")
        
        system_maintenance = SystemMaintenance()
        
        if not dry_run:
            try:
                # Check system resources
                resources = system_maintenance.check_system_resources()
                self.stdout.write(f"System resources: {resources}")
                
                # Check disk space
                disk_ok = system_maintenance.check_disk_space()
                if not disk_ok:
                    self.stdout.write(self.style.WARNING("Low disk space detected"))
                
                self.stdout.write(self.style.SUCCESS("System maintenance completed"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"System maintenance failed: {e}"))
        else:
            self.stdout.write("Would perform system maintenance")
```

### **2. Automated Maintenance Cron Jobs**

#### **Kubernetes CronJob Configuration**
```yaml
# k8s/production/maintenance-cronjobs.yaml
apiVersion: batch/v1beta1
kind: CronJob
metadata:
  name: database-maintenance
  namespace: saas-production
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: maintenance
            image: saas-backend:latest
            command:
            - python
            - manage.py
            - maintenance
            - --task
            - database
            env:
            - name: DJANGO_SETTINGS_MODULE
              value: "core.settings.production"
            - name: DATABASE_URL
              valueFrom:
                secretKeyRef:
                  name: database-secrets
                  key: url
            resources:
              requests:
                memory: "512Mi"
                cpu: "250m"
              limits:
                memory: "1Gi"
                cpu: "500m"
          restartPolicy: OnFailure

---
apiVersion: batch/v1beta1
kind: CronJob
metadata:
  name: cache-maintenance
  namespace: saas-production
spec:
  schedule: "0 3 * * *"  # Daily at 3 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: maintenance
            image: saas-backend:latest
            command:
            - python
            - manage.py
            - maintenance
            - --task
            - cache
            env:
            - name: DJANGO_SETTINGS_MODULE
              value: "core.settings.production"
            - name: REDIS_URL
              valueFrom:
                secretKeyRef:
                  name: redis-secrets
                  key: url
            resources:
              requests:
                memory: "256Mi"
                cpu: "100m"
              limits:
                memory: "512Mi"
                cpu: "250m"
          restartPolicy: OnFailure

---
apiVersion: batch/v1beta1
kind: CronJob
metadata:
  name: log-maintenance
  namespace: saas-production
spec:
  schedule: "0 4 * * *"  # Daily at 4 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: maintenance
            image: saas-backend:latest
            command:
            - python
            - manage.py
            - maintenance
            - --task
            - logs
            volumeMounts:
            - name: logs-volume
              mountPath: /app/logs
          volumes:
          - name: logs-volume
            persistentVolumeClaim:
              claimName: logs-pvc
          restartPolicy: OnFailure

---
apiVersion: batch/v1beta1
kind: CronJob
metadata:
  name: system-maintenance
  namespace: saas-production
spec:
  schedule: "0 5 * * *"  # Daily at 5 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: maintenance
            image: saas-backend:latest
            command:
            - python
            - manage.py
            - maintenance
            - --task
            - system
            env:
            - name: DJANGO_SETTINGS_MODULE
              value: "core.settings.production"
            resources:
              requests:
                memory: "256Mi"
                cpu: "100m"
              limits:
                memory: "512Mi"
                cpu: "250m"
          restartPolicy: OnFailure
```

### **3. Maintenance Monitoring and Alerting**

#### **Maintenance Health Checks**
```python
# backend/app_main/maintenance/health_checks.py
import logging
from django.core.management.base import BaseCommand
from django.conf import settings
from datetime import datetime, timedelta
import requests

logger = logging.getLogger(__name__)

class MaintenanceHealthCheck:
    """Health checks for maintenance tasks."""
    
    def __init__(self):
        pass
    
    def check_database_maintenance(self):
        """Check if database maintenance is running properly."""
        try:
            from django.db import connection
            
            with connection.cursor() as cursor:
                # Check if VACUUM was run recently
                cursor.execute("""
                    SELECT last_vacuum, last_autovacuum 
                    FROM pg_stat_user_tables 
                    WHERE schemaname = 'public';
                """)
                vacuum_info = cursor.fetchall()
                
                # Check database size
                cursor.execute("""
                    SELECT pg_size_pretty(pg_database_size('saas_production'));
                """)
                db_size = cursor.fetchone()[0]
                
                # Check for long-running queries
                cursor.execute("""
                    SELECT query, now() - query_start as duration
                    FROM pg_stat_activity 
                    WHERE state = 'active' 
                    AND query NOT LIKE '%pg_stat_activity%';
                """)
                long_queries = cursor.fetchall()
                
                return {
                    'status': 'healthy',
                    'vacuum_info': vacuum_info,
                    'database_size': db_size,
                    'long_queries': long_queries
                }
        except Exception as e:
            logger.error(f"Database maintenance health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }
    
    def check_cache_maintenance(self):
        """Check if cache maintenance is running properly."""
        try:
            import redis
            r = redis.from_url(settings.REDIS_URL)
            
            # Check cache memory usage
            info = r.info()
            memory_usage = info.get('used_memory_human', 'Unknown')
            
            # Check cache hit rate
            keyspace_hits = info.get('keyspace_hits', 0)
            keyspace_misses = info.get('keyspace_misses', 0)
            
            if keyspace_hits + keyspace_misses > 0:
                hit_rate = keyspace_hits / (keyspace_hits + keyspace_misses) * 100
            else:
                hit_rate = 0
            
            return {
                'status': 'healthy',
                'memory_usage': memory_usage,
                'hit_rate': hit_rate
            }
        except Exception as e:
            logger.error(f"Cache maintenance health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }
    
    def check_log_maintenance(self):
        """Check if log maintenance is running properly."""
        try:
            import os
            from datetime import datetime
            
            log_dir = settings.LOG_DIR
            log_files = []
            
            for filename in os.listdir(log_dir):
                if filename.endswith('.log'):
                    filepath = os.path.join(log_dir, filename)
                    file_size = os.path.getsize(filepath)
                    file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                    
                    log_files.append({
                        'name': filename,
                        'size': file_size,
                        'modified': file_time
                    })
            
            # Check for large log files (> 100MB)
            large_files = [f for f in log_files if f['size'] > 100 * 1024 * 1024]
            
            # Check for old log files (> 7 days)
            cutoff_date = datetime.now() - timedelta(days=7)
            old_files = [f for f in log_files if f['modified'] < cutoff_date]
            
            return {
                'status': 'healthy',
                'total_files': len(log_files),
                'large_files': len(large_files),
                'old_files': len(old_files)
            }
        except Exception as e:
            logger.error(f"Log maintenance health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }
    
    def check_system_maintenance(self):
        """Check if system maintenance is running properly."""
        try:
            import psutil
            
            # Check CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Check memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Check disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            
            # Check if system resources are within acceptable limits
            cpu_ok = cpu_percent < 80
            memory_ok = memory_percent < 80
            disk_ok = disk_percent < 80
            
            return {
                'status': 'healthy' if all([cpu_ok, memory_ok, disk_ok]) else 'warning',
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent,
                'disk_percent': disk_percent,
                'cpu_ok': cpu_ok,
                'memory_ok': memory_ok,
                'disk_ok': disk_ok
            }
        except Exception as e:
            logger.error(f"System maintenance health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }

class HealthCheckCommand(BaseCommand):
    """Django management command for maintenance health checks."""
    
    help = 'Check maintenance system health'
    
    def handle(self, *args, **options):
        health_checker = MaintenanceHealthCheck()
        
        self.stdout.write("Performing maintenance health checks...")
        
        # Check database maintenance
        db_health = health_checker.check_database_maintenance()
        self.stdout.write(f"Database maintenance: {db_health['status']}")
        
        # Check cache maintenance
        cache_health = health_checker.check_cache_maintenance()
        self.stdout.write(f"Cache maintenance: {cache_health['status']}")
        
        # Check log maintenance
        log_health = health_checker.check_log_maintenance()
        self.stdout.write(f"Log maintenance: {log_health['status']}")
        
        # Check system maintenance
        system_health = health_checker.check_system_maintenance()
        self.stdout.write(f"System maintenance: {system_health['status']}")
        
        # Overall health status
        all_healthy = all([
            db_health['status'] == 'healthy',
            cache_health['status'] == 'healthy',
            log_health['status'] == 'healthy',
            system_health['status'] in ['healthy', 'warning']
        ])
        
        if all_healthy:
            self.stdout.write(self.style.SUCCESS("All maintenance systems are healthy"))
        else:
            self.stdout.write(self.style.WARNING("Some maintenance systems need attention"))
```

### **4. Integration Checklist**

#### **Maintenance System Integration**
- [ ] **Automated Maintenance**: Automated maintenance tasks implemented
- [ ] **Database Maintenance**: Database maintenance procedures
- [ ] **Cache Maintenance**: Cache maintenance procedures
- [ ] **Log Maintenance**: Log maintenance procedures
- [ ] **System Maintenance**: System maintenance procedures
- [ ] **Health Checks**: Maintenance health checks
- [ ] **Monitoring**: Maintenance monitoring
- [ ] **Alerting**: Maintenance alerting

### **5. References**

- **Django Management Commands**: [https://docs.djangoproject.com/en/4.2/howto/custom-management-commands/](https://docs.djangoproject.com/en/4.2/howto/custom-management-commands/)
- **PostgreSQL Maintenance**: [https://www.postgresql.org/docs/current/maintenance.html](https://www.postgresql.org/docs/current/maintenance.html)
- **Redis Maintenance**: [https://redis.io/topics/admin](https://redis.io/topics/admin)
- **Kubernetes CronJobs**: [https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) 