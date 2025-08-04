# Production Deployment Implementation
## Phase 10: Complete Production Deployment Setup

### Overview

This document provides the complete production deployment implementation for the multi-tenant SaaS application, including production infrastructure, deployment procedures, and operational considerations.

### **1. Production Infrastructure**

#### **Kubernetes Production Cluster**
```yaml
# k8s/production/cluster-config.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: saas-production
  labels:
    name: saas-production
    environment: production
    tier: production

---
apiVersion: v1
kind: ResourceQuota
metadata:
  name: saas-production-quota
  namespace: saas-production
spec:
  hard:
    requests.cpu: "8"
    requests.memory: 16Gi
    limits.cpu: "16"
    limits.memory: 32Gi
    requests.storage: 100Gi
    persistentvolumeclaims: "10"
    services: "20"
    services.loadbalancers: "5"

---
apiVersion: v1
kind: LimitRange
metadata:
  name: saas-production-limits
  namespace: saas-production
spec:
  limits:
  - default:
      cpu: 1000m
      memory: 1Gi
    defaultRequest:
      cpu: 500m
      memory: 512Mi
    type: Container
  - default:
      cpu: 500m
      memory: 512Mi
    defaultRequest:
      cpu: 250m
      memory: 256Mi
    type: Pod
```

#### **Production Database Configuration**
```yaml
# k8s/production/database.yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres-production
  namespace: saas-production
spec:
  serviceName: postgres-production
  replicas: 1
  selector:
    matchLabels:
      app: postgres-production
  template:
    metadata:
      labels:
        app: postgres-production
    spec:
      containers:
      - name: postgres
        image: postgres:15
        ports:
        - containerPort: 5432
        env:
        - name: POSTGRES_DB
          value: "saas_production"
        - name: POSTGRES_USER
          value: "saas_user"
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secrets
              key: password
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
        - name: postgres-config
          mountPath: /etc/postgresql/postgresql.conf
          subPath: postgresql.conf
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        livenessProbe:
          exec:
            command:
            - pg_isready
            - -U
            - saas_user
            - -d
            - saas_production
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          exec:
            command:
            - pg_isready
            - -U
            - saas_user
            - -d
            - saas_production
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: postgres-config
        configMap:
          name: postgres-config
  volumeClaimTemplates:
  - metadata:
      name: postgres-storage
    spec:
      accessModes: ["ReadWriteOnce"]
      storageClassName: "ssd"
      resources:
        requests:
          storage: 100Gi

---
apiVersion: v1
kind: Service
metadata:
  name: postgres-production
  namespace: saas-production
spec:
  selector:
    app: postgres-production
  ports:
  - port: 5432
    targetPort: 5432
  type: ClusterIP

---
apiVersion: v1
kind: ConfigMap
metadata:
  name: postgres-config
  namespace: saas-production
data:
  postgresql.conf: |
    # Production PostgreSQL Configuration
    max_connections = 200
    shared_buffers = 1GB
    effective_cache_size = 3GB
    maintenance_work_mem = 256MB
    checkpoint_completion_target = 0.9
    wal_buffers = 16MB
    default_statistics_target = 100
    random_page_cost = 1.1
    effective_io_concurrency = 200
    work_mem = 4MB
    min_wal_size = 1GB
    max_wal_size = 4GB
    max_worker_processes = 8
    max_parallel_workers_per_gather = 4
    max_parallel_workers = 8
    max_parallel_maintenance_workers = 4
```

#### **Production Redis Configuration**
```yaml
# k8s/production/redis.yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: redis-production
  namespace: saas-production
spec:
  serviceName: redis-production
  replicas: 3
  selector:
    matchLabels:
      app: redis-production
  template:
    metadata:
      labels:
        app: redis-production
    spec:
      containers:
      - name: redis
        image: redis:7-alpine
        ports:
        - containerPort: 6379
        command:
        - redis-server
        - /etc/redis/redis.conf
        volumeMounts:
        - name: redis-storage
          mountPath: /data
        - name: redis-config
          mountPath: /etc/redis/redis.conf
          subPath: redis.conf
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          exec:
            command:
            - redis-cli
            - ping
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          exec:
            command:
            - redis-cli
            - ping
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: redis-config
        configMap:
          name: redis-config
  volumeClaimTemplates:
  - metadata:
      name: redis-storage
    spec:
      accessModes: ["ReadWriteOnce"]
      storageClassName: "ssd"
      resources:
        requests:
          storage: 10Gi

---
apiVersion: v1
kind: Service
metadata:
  name: redis-production
  namespace: saas-production
spec:
  selector:
    app: redis-production
  ports:
  - port: 6379
    targetPort: 6379
  type: ClusterIP

---
apiVersion: v1
kind: ConfigMap
metadata:
  name: redis-config
  namespace: saas-production
data:
  redis.conf: |
    # Production Redis Configuration
    bind 0.0.0.0
    port 6379
    timeout 0
    tcp-keepalive 300
    daemonize no
    supervised no
    pidfile /var/run/redis_6379.pid
    loglevel notice
    logfile ""
    databases 16
    save 900 1
    save 300 10
    save 60 10000
    stop-writes-on-bgsave-error yes
    rdbcompression yes
    rdbchecksum yes
    dbfilename dump.rdb
    dir /data
    maxmemory 512mb
    maxmemory-policy allkeys-lru
    appendonly yes
    appendfilename "appendonly.aof"
    appendfsync everysec
    no-appendfsync-on-rewrite no
    auto-aof-rewrite-percentage 100
    auto-aof-rewrite-min-size 64mb
    aof-load-truncated yes
    aof-use-rdb-preamble yes
```

### **2. Production Application Deployment**

#### **Backend Production Deployment**
```yaml
# k8s/production/backend.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend-production
  namespace: saas-production
spec:
  replicas: 5
  selector:
    matchLabels:
      app: backend-production
  template:
    metadata:
      labels:
        app: backend-production
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
        prometheus.io/path: "/metrics/"
    spec:
      containers:
      - name: backend
        image: saas-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: DJANGO_SETTINGS_MODULE
          value: "core.settings.production"
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: database-secrets
              key: url
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: redis-secrets
              key: url
        - name: SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: secret-key
        - name: ALLOWED_HOSTS
          value: "api.yourapp.com,localhost,127.0.0.1"
        - name: DEBUG
          value: "False"
        - name: CORS_ALLOWED_ORIGINS
          value: "https://yourapp.com,https://www.yourapp.com"
        - name: EMAIL_HOST
          valueFrom:
            secretKeyRef:
              name: email-secrets
              key: host
        - name: EMAIL_PORT
          value: "587"
        - name: EMAIL_HOST_USER
          valueFrom:
            secretKeyRef:
              name: email-secrets
              key: user
        - name: EMAIL_HOST_PASSWORD
          valueFrom:
            secretKeyRef:
              name: email-secrets
              key: password
        - name: SENTRY_DSN
          valueFrom:
            secretKeyRef:
              name: monitoring-secrets
              key: sentry-dsn
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health/
            port: 8000
          initialDelaySeconds: 60
          periodSeconds: 30
          timeoutSeconds: 10
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready/
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        startupProbe:
          httpGet:
            path: /health/
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 30
        volumeMounts:
        - name: static-files
          mountPath: /app/static
        - name: media-files
          mountPath: /app/media
        - name: logs
          mountPath: /app/logs
      volumes:
      - name: static-files
        persistentVolumeClaim:
          claimName: static-files-pvc
      - name: media-files
        persistentVolumeClaim:
          claimName: media-files-pvc
      - name: logs
        persistentVolumeClaim:
          claimName: logs-pvc
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000

---
apiVersion: v1
kind: Service
metadata:
  name: backend-production
  namespace: saas-production
spec:
  selector:
    app: backend-production
  ports:
  - port: 8000
    targetPort: 8000
  type: ClusterIP

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: static-files-pvc
  namespace: saas-production
spec:
  accessModes:
    - ReadWriteMany
  storageClassName: "ssd"
  resources:
    requests:
      storage: 10Gi

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: media-files-pvc
  namespace: saas-production
spec:
  accessModes:
    - ReadWriteMany
  storageClassName: "ssd"
  resources:
    requests:
      storage: 50Gi

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: logs-pvc
  namespace: saas-production
spec:
  accessModes:
    - ReadWriteMany
  storageClassName: "ssd"
  resources:
    requests:
      storage: 20Gi
```

#### **Frontend Production Deployment**
```yaml
# k8s/production/frontend.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend-production
  namespace: saas-production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: frontend-production
  template:
    metadata:
      labels:
        app: frontend-production
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "80"
        prometheus.io/path: "/metrics"
    spec:
      containers:
      - name: frontend
        image: saas-frontend:latest
        ports:
        - containerPort: 80
        env:
        - name: NEXT_PUBLIC_API_URL
          value: "https://api.yourapp.com"
        - name: NEXT_PUBLIC_APP_URL
          value: "https://yourapp.com"
        - name: NODE_ENV
          value: "production"
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health/
            port: 80
          initialDelaySeconds: 30
          periodSeconds: 30
          timeoutSeconds: 10
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /
            port: 80
          initialDelaySeconds: 10
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        volumeMounts:
        - name: static-files
          mountPath: /usr/share/nginx/html/static
        - name: logs
          mountPath: /var/log/nginx
      volumes:
      - name: static-files
        persistentVolumeClaim:
          claimName: frontend-static-pvc
      - name: logs
        persistentVolumeClaim:
          claimName: frontend-logs-pvc
      securityContext:
        runAsNonRoot: true
        runAsUser: 101
        fsGroup: 101

---
apiVersion: v1
kind: Service
metadata:
  name: frontend-production
  namespace: saas-production
spec:
  selector:
    app: frontend-production
  ports:
  - port: 80
    targetPort: 80
  type: ClusterIP

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: frontend-static-pvc
  namespace: saas-production
spec:
  accessModes:
    - ReadWriteMany
  storageClassName: "ssd"
  resources:
    requests:
      storage: 5Gi

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: frontend-logs-pvc
  namespace: saas-production
spec:
  accessModes:
    - ReadWriteMany
  storageClassName: "ssd"
  resources:
    requests:
      storage: 5Gi
```

### **3. Production Load Balancer and Ingress**

#### **Production Ingress Configuration**
```yaml
# k8s/production/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: saas-production-ingress
  namespace: saas-production
  annotations:
    kubernetes.io/ingress.class: "nginx"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
    nginx.ingress.kubernetes.io/proxy-body-size: "10m"
    nginx.ingress.kubernetes.io/proxy-connect-timeout: "60"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "60"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "60"
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
    nginx.ingress.kubernetes.io/whitelist-source-range: "0.0.0.0/0"
    nginx.ingress.kubernetes.io/enable-cors: "true"
    nginx.ingress.kubernetes.io/cors-allow-origin: "https://yourapp.com"
    nginx.ingress.kubernetes.io/cors-allow-methods: "GET, POST, PUT, DELETE, OPTIONS"
    nginx.ingress.kubernetes.io/cors-allow-headers: "DNT,User-Agent,X-Requested-With,If-Modified-Since,Cache-Control,Content-Type,Range,Authorization"
spec:
  tls:
  - hosts:
    - yourapp.com
    - www.yourapp.com
    - api.yourapp.com
    secretName: saas-production-tls
  rules:
  - host: yourapp.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: frontend-production
            port:
              number: 80
  - host: www.yourapp.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: frontend-production
            port:
              number: 80
  - host: api.yourapp.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: backend-production
            port:
              number: 8000
```

#### **Production Load Balancer**
```yaml
# k8s/production/load-balancer.yaml
apiVersion: v1
kind: Service
metadata:
  name: load-balancer
  namespace: saas-production
  annotations:
    service.beta.kubernetes.io/aws-load-balancer-type: "nlb"
    service.beta.kubernetes.io/aws-load-balancer-nlb-target-type: "ip"
    service.beta.kubernetes.io/aws-load-balancer-scheme: "internet-facing"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-protocol: "HTTP"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-port: "80"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-path: "/health/"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-interval: "30"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-timeout: "5"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-healthy-threshold: "2"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-unhealthy-threshold: "2"
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 80
    protocol: TCP
    name: http
  - port: 443
    targetPort: 443
    protocol: TCP
    name: https
  selector:
    app: nginx-ingress
```

### **4. Production Monitoring and Logging**

#### **Production Monitoring Setup**
```yaml
# k8s/production/monitoring.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: prometheus-production
  namespace: saas-production
spec:
  replicas: 1
  selector:
    matchLabels:
      app: prometheus-production
  template:
    metadata:
      labels:
        app: prometheus-production
    spec:
      containers:
      - name: prometheus
        image: prom/prometheus:latest
        ports:
        - containerPort: 9090
        volumeMounts:
        - name: prometheus-config
          mountPath: /etc/prometheus
        - name: prometheus-storage
          mountPath: /prometheus
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: grafana-production
  namespace: saas-production
spec:
  replicas: 1
  selector:
    matchLabels:
      app: grafana-production
  template:
    metadata:
      labels:
        app: grafana-production
    spec:
      containers:
      - name: grafana
        image: grafana/grafana:latest
        ports:
        - containerPort: 3000
        env:
        - name: GF_SECURITY_ADMIN_PASSWORD
          valueFrom:
            secretKeyRef:
              name: grafana-secrets
              key: admin-password
        volumeMounts:
        - name: grafana-storage
          mountPath: /var/lib/grafana
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: prometheus-storage
  namespace: saas-production
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: "ssd"
  resources:
    requests:
      storage: 50Gi

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: grafana-storage
  namespace: saas-production
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: "ssd"
  resources:
    requests:
      storage: 10Gi
```

### **5. Production Backup and Disaster Recovery**

#### **Automated Backup System**
```yaml
# k8s/production/backup.yaml
apiVersion: batch/v1beta1
kind: CronJob
metadata:
  name: database-backup
  namespace: saas-production
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15
            command:
            - /bin/bash
            - -c
            - |
              pg_dump -h postgres-production -U saas_user -d saas_production | gzip > /backup/db-backup-$(date +%Y%m%d_%H%M%S).sql.gz
            env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: postgres-secrets
                  key: password
            volumeMounts:
            - name: backup-storage
              mountPath: /backup
          volumes:
          - name: backup-storage
            persistentVolumeClaim:
              claimName: backup-storage-pvc
          restartPolicy: OnFailure

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: backup-storage-pvc
  namespace: saas-production
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: "ssd"
  resources:
    requests:
      storage: 100Gi
```

### **6. Integration Checklist**

#### **Production Deployment Integration**
- [ ] **Production Infrastructure**: Complete production infrastructure
- [ ] **Database Setup**: Production database configured
- [ ] **Cache Setup**: Production cache configured
- [ ] **Application Deployment**: Production application deployed
- [ ] **Load Balancer**: Load balancer configured
- [ ] **SSL/TLS**: SSL certificates configured
- [ ] **Monitoring**: Production monitoring setup
- [ ] **Backup System**: Automated backup system

### **7. References**

- **Kubernetes Production**: [https://kubernetes.io/docs/setup/production-environment/](https://kubernetes.io/docs/setup/production-environment/)
- **PostgreSQL Production**: [https://www.postgresql.org/docs/current/runtime-config.html](https://www.postgresql.org/docs/current/runtime-config.html)
- **Redis Production**: [https://redis.io/topics/admin](https://redis.io/topics/admin)
- **Nginx Ingress**: [https://kubernetes.github.io/ingress-nginx/](https://kubernetes.github.io/ingress-nginx/) 