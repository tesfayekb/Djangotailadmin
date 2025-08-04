# Deployment Pipeline Implementation
## Phase 10: Complete Deployment Pipeline Setup

### Overview

This document provides the complete deployment pipeline implementation for the multi-tenant SaaS application, including CI/CD automation, deployment strategies, and production deployment procedures.

### **1. CI/CD Pipeline Architecture**

#### **Pipeline Stages**
```yaml
# .github/workflows/complete-pipeline.yml
name: Complete CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  release:
    types: [published]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}
  KUBERNETES_NAMESPACE: saas-production

jobs:
  # Code Quality and Security
  code-quality:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        cd backend
        pip install -r requirements.txt
        pip install flake8 black isort bandit safety
    
    - name: Code formatting check
      run: |
        cd backend
        black --check .
        isort --check-only .
    
    - name: Linting
      run: |
        cd backend
        flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
        flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics
    
    - name: Security audit
      run: |
        cd backend
        bandit -r . -f json -o bandit-report.json
        safety check --json --output safety-report.json
    
    - name: Set up Node.js
      uses: actions/setup-node@v4
      with:
        node-version: '18'
        cache: 'npm'
        cache-dependency-path: frontend/tailadmin-custom/package-lock.json
    
    - name: Frontend linting
      run: |
        cd frontend/tailadmin-custom
        npm ci
        npm run lint
        npm run type-check

  # Testing Stage
  test:
    runs-on: ubuntu-latest
    needs: code-quality
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: test_db
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
      
      redis:
        image: redis:7-alpine
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 6379:6379
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install backend dependencies
      run: |
        cd backend
        pip install -r requirements.txt
    
    - name: Run backend tests
      run: |
        cd backend
        python manage.py test --settings=core.settings.test --verbosity=2 --parallel
    
    - name: Run backend tests with coverage
      run: |
        cd backend
        coverage run --source='.' manage.py test --settings=core.settings.test
        coverage report
        coverage xml
    
    - name: Set up Node.js
      uses: actions/setup-node@v4
      with:
        node-version: '18'
        cache: 'npm'
        cache-dependency-path: frontend/tailadmin-custom/package-lock.json
    
    - name: Install frontend dependencies
      run: |
        cd frontend/tailadmin-custom
        npm ci
    
    - name: Run frontend tests
      run: |
        cd frontend/tailadmin-custom
        npm test -- --coverage --watchAll=false
    
    - name: Run E2E tests
      run: |
        cd frontend/tailadmin-custom
        npm run test:e2e

  # Security Scanning
  security-scan:
    runs-on: ubuntu-latest
    needs: test
    steps:
    - uses: actions/checkout@v4
    
    - name: Run Trivy vulnerability scanner
      uses: aquasecurity/trivy-action@master
      with:
        scan-type: 'fs'
        scan-ref: '.'
        format: 'sarif'
        output: 'trivy-results.sarif'
    
    - name: Upload Trivy scan results
      uses: github/codeql-action/upload-sarif@v2
      with:
        sarif_file: 'trivy-results.sarif'

  # Build Stage
  build:
    runs-on: ubuntu-latest
    needs: [test, security-scan]
    if: github.ref == 'refs/heads/main' || github.event_name == 'release'
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v3
    
    - name: Log in to Container Registry
      uses: docker/login-action@v3
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ github.actor }}
        password: ${{ secrets.GITHUB_TOKEN }}
    
    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v5
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=ref,event=pr
          type=semver,pattern={{version}}
          type=semver,pattern={{major}}.{{minor}}
          type=sha
    
    - name: Build and push backend image
      uses: docker/build-push-action@v5
      with:
        context: ./backend
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max
    
    - name: Build and push frontend image
      uses: docker/build-push-action@v5
      with:
        context: ./frontend/tailadmin-custom
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

  # Deploy to Staging
  deploy-staging:
    runs-on: ubuntu-latest
    needs: build
    if: github.ref == 'refs/heads/develop'
    environment: staging
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up kubectl
      uses: azure/setup-kubectl@v3
      with:
        version: 'latest'
    
    - name: Configure kubectl
      run: |
        echo "${{ secrets.STAGING_KUBE_CONFIG }}" | base64 -d > kubeconfig
        export KUBECONFIG=kubeconfig
    
    - name: Deploy to staging
      run: |
        # Update image tags
        sed -i "s|saas-backend:latest|${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}/backend:${{ github.sha }}|g" k8s/staging/backend.yaml
        sed -i "s|saas-frontend:latest|${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}/frontend:${{ github.sha }}|g" k8s/staging/frontend.yaml
        
        # Apply staging configuration
        kubectl apply -f k8s/staging/
        
        # Wait for deployment
        kubectl rollout status deployment/backend -n saas-staging
        kubectl rollout status deployment/frontend -n saas-staging
    
    - name: Run staging tests
      run: |
        # Run smoke tests against staging
        ./scripts/smoke-tests.sh staging

  # Deploy to Production
  deploy-production:
    runs-on: ubuntu-latest
    needs: build
    if: github.ref == 'refs/heads/main' || github.event_name == 'release'
    environment: production
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up kubectl
      uses: azure/setup-kubectl@v3
      with:
        version: 'latest'
    
    - name: Configure kubectl
      run: |
        echo "${{ secrets.PRODUCTION_KUBE_CONFIG }}" | base64 -d > kubeconfig
        export KUBECONFIG=kubeconfig
    
    - name: Deploy to production
      run: |
        # Update image tags
        sed -i "s|saas-backend:latest|${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}/backend:${{ github.sha }}|g" k8s/production/backend.yaml
        sed -i "s|saas-frontend:latest|${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}/frontend:${{ github.sha }}|g" k8s/production/frontend.yaml
        
        # Apply production configuration
        kubectl apply -f k8s/production/
        
        # Wait for deployment
        kubectl rollout status deployment/backend -n ${{ env.KUBERNETES_NAMESPACE }}
        kubectl rollout status deployment/frontend -n ${{ env.KUBERNETES_NAMESPACE }}
    
    - name: Run production tests
      run: |
        # Run smoke tests against production
        ./scripts/smoke-tests.sh production
    
    - name: Notify deployment
      run: |
        # Send deployment notifications
        ./scripts/notify-deployment.sh production ${{ github.sha }}

  # Post-Deployment Monitoring
  post-deployment:
    runs-on: ubuntu-latest
    needs: deploy-production
    if: github.ref == 'refs/heads/main' || github.event_name == 'release'
    steps:
    - uses: actions/checkout@v4
    
    - name: Health check
      run: |
        # Wait for services to be healthy
        sleep 60
        
        # Check health endpoints
        curl -f https://api.yourapp.com/health/ || exit 1
        curl -f https://yourapp.com/health/ || exit 1
    
    - name: Performance test
      run: |
        # Run performance tests
        ./scripts/performance-test.sh production
    
    - name: Monitor deployment
      run: |
        # Monitor deployment for 10 minutes
        ./scripts/monitor-deployment.sh production 600
```

### **2. Deployment Strategies**

#### **Blue-Green Deployment**
```yaml
# k8s/production/blue-green-deployment.yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: backend-rollout
  namespace: saas-production
spec:
  replicas: 3
  strategy:
    blueGreen:
      activeService: backend-active
      previewService: backend-preview
      autoPromotionEnabled: false
      scaleDownDelaySeconds: 30
      prePromotionAnalysis:
        templates:
        - templateName: success-rate
        args:
        - name: service-name
          value: backend-active
      postPromotionAnalysis:
        templates:
        - templateName: success-rate
        args:
        - name: service-name
          value: backend-active
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
      - name: backend
        image: saas-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: ENVIRONMENT
          value: "production"
        - name: VERSION
          value: "{{ .Values.version }}"
        livenessProbe:
          httpGet:
            path: /health/
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready/
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"

---
apiVersion: v1
kind: Service
metadata:
  name: backend-active
  namespace: saas-production
spec:
  selector:
    app: backend
    version: active
  ports:
  - port: 8000
    targetPort: 8000
  type: ClusterIP

---
apiVersion: v1
kind: Service
metadata:
  name: backend-preview
  namespace: saas-production
spec:
  selector:
    app: backend
    version: preview
  ports:
  - port: 8000
    targetPort: 8000
  type: ClusterIP
```

#### **Canary Deployment**
```yaml
# k8s/production/canary-deployment.yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: frontend-rollout
  namespace: saas-production
spec:
  replicas: 5
  strategy:
    canary:
      steps:
      - setWeight: 20
      - pause: {duration: 60s}
      - setWeight: 40
      - pause: {duration: 60s}
      - setWeight: 60
      - pause: {duration: 60s}
      - setWeight: 80
      - pause: {duration: 60s}
      - setWeight: 100
      analysis:
        templates:
        - templateName: success-rate
        args:
        - name: service-name
          value: frontend-service
        - name: baseline
          value: frontend-baseline
        - name: canary
          value: frontend-canary
  selector:
    matchLabels:
      app: frontend
  template:
    metadata:
      labels:
        app: frontend
    spec:
      containers:
      - name: frontend
        image: saas-frontend:latest
        ports:
        - containerPort: 80
        env:
        - name: ENVIRONMENT
          value: "production"
        - name: VERSION
          value: "{{ .Values.version }}"
        livenessProbe:
          httpGet:
            path: /health/
            port: 80
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /
            port: 80
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
```

### **3. Deployment Automation Scripts**

#### **Deployment Script**
```bash
#!/bin/bash
# scripts/deploy.sh

set -e

# Configuration
ENVIRONMENT=${1:-staging}
VERSION=${2:-latest}
NAMESPACE="saas-${ENVIRONMENT}"
REGISTRY="ghcr.io"
IMAGE_NAME="your-org/your-repo"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if kubectl is installed
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed"
        exit 1
    fi
    
    # Check if helm is installed
    if ! command -v helm &> /dev/null; then
        log_error "helm is not installed"
        exit 1
    fi
    
    # Check if namespace exists
    if ! kubectl get namespace $NAMESPACE &> /dev/null; then
        log_warn "Namespace $NAMESPACE does not exist, creating..."
        kubectl create namespace $NAMESPACE
    fi
    
    log_info "Prerequisites check completed"
}

backup_current_deployment() {
    log_info "Creating backup of current deployment..."
    
    BACKUP_DIR="backups/$(date +%Y%m%d_%H%M%S)"
    mkdir -p $BACKUP_DIR
    
    # Backup current deployment
    kubectl get all -n $NAMESPACE -o yaml > $BACKUP_DIR/current-deployment.yaml
    
    # Backup secrets and configmaps
    kubectl get secrets -n $NAMESPACE -o yaml > $BACKUP_DIR/secrets.yaml
    kubectl get configmaps -n $NAMESPACE -o yaml > $BACKUP_DIR/configmaps.yaml
    
    log_info "Backup created in $BACKUP_DIR"
}

update_images() {
    log_info "Updating image tags..."
    
    # Update backend image
    kubectl set image deployment/backend backend=$REGISTRY/$IMAGE_NAME/backend:$VERSION -n $NAMESPACE
    
    # Update frontend image
    kubectl set image deployment/frontend frontend=$REGISTRY/$IMAGE_NAME/frontend:$VERSION -n $NAMESPACE
    
    log_info "Image tags updated"
}

deploy_application() {
    log_info "Deploying application to $ENVIRONMENT..."
    
    # Apply Kubernetes manifests
    kubectl apply -f k8s/$ENVIRONMENT/ -n $NAMESPACE
    
    # Wait for deployments to be ready
    log_info "Waiting for deployments to be ready..."
    kubectl rollout status deployment/backend -n $NAMESPACE --timeout=300s
    kubectl rollout status deployment/frontend -n $NAMESPACE --timeout=300s
    
    log_info "Application deployed successfully"
}

run_health_checks() {
    log_info "Running health checks..."
    
    # Get service URLs
    BACKEND_URL=$(kubectl get service backend-service -n $NAMESPACE -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
    FRONTEND_URL=$(kubectl get service frontend-service -n $NAMESPACE -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
    
    # Health check backend
    if curl -f http://$BACKEND_URL:8000/health/; then
        log_info "Backend health check passed"
    else
        log_error "Backend health check failed"
        return 1
    fi
    
    # Health check frontend
    if curl -f http://$FRONTEND_URL/health/; then
        log_info "Frontend health check passed"
    else
        log_error "Frontend health check failed"
        return 1
    fi
    
    log_info "All health checks passed"
}

run_smoke_tests() {
    log_info "Running smoke tests..."
    
    # Run smoke tests
    ./scripts/smoke-tests.sh $ENVIRONMENT
    
    if [ $? -eq 0 ]; then
        log_info "Smoke tests passed"
    else
        log_error "Smoke tests failed"
        return 1
    fi
}

rollback_deployment() {
    log_info "Rolling back deployment..."
    
    # Rollback backend
    kubectl rollout undo deployment/backend -n $NAMESPACE
    
    # Rollback frontend
    kubectl rollout undo deployment/frontend -n $NAMESPACE
    
    # Wait for rollback to complete
    kubectl rollout status deployment/backend -n $NAMESPACE --timeout=300s
    kubectl rollout status deployment/frontend -n $NAMESPACE --timeout=300s
    
    log_info "Rollback completed"
}

notify_deployment() {
    log_info "Sending deployment notifications..."
    
    # Send Slack notification
    if [ -n "$SLACK_WEBHOOK_URL" ]; then
        curl -X POST -H 'Content-type: application/json' \
            --data "{\"text\":\"Deployment to $ENVIRONMENT completed successfully - Version: $VERSION\"}" \
            $SLACK_WEBHOOK_URL
    fi
    
    # Send email notification
    if [ -n "$EMAIL_RECIPIENTS" ]; then
        echo "Deployment to $ENVIRONMENT completed successfully - Version: $VERSION" | \
        mail -s "Deployment Notification" $EMAIL_RECIPIENTS
    fi
    
    log_info "Notifications sent"
}

# Main deployment process
main() {
    log_info "Starting deployment to $ENVIRONMENT with version $VERSION"
    
    check_prerequisites
    backup_current_deployment
    update_images
    deploy_application
    
    # Wait for services to be ready
    sleep 30
    
    if run_health_checks && run_smoke_tests; then
        log_info "Deployment completed successfully"
        notify_deployment
    else
        log_error "Deployment failed, rolling back..."
        rollback_deployment
        exit 1
    fi
}

# Run main function
main "$@"
```

#### **Smoke Tests Script**
```bash
#!/bin/bash
# scripts/smoke-tests.sh

set -e

ENVIRONMENT=${1:-staging}
TIMEOUT=${2:-60}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Get service URLs based on environment
get_service_urls() {
    if [ "$ENVIRONMENT" = "production" ]; then
        BACKEND_URL="https://api.yourapp.com"
        FRONTEND_URL="https://yourapp.com"
    else
        BACKEND_URL="https://api-staging.yourapp.com"
        FRONTEND_URL="https://staging.yourapp.com"
    fi
}

# Test API endpoints
test_api_endpoints() {
    log_info "Testing API endpoints..."
    
    # Test health endpoint
    if curl -f -s "$BACKEND_URL/health/" > /dev/null; then
        log_info "✓ Health endpoint working"
    else
        log_error "✗ Health endpoint failed"
        return 1
    fi
    
    # Test authentication endpoint
    if curl -f -s "$BACKEND_URL/api/auth/login/" > /dev/null; then
        log_info "✓ Authentication endpoint working"
    else
        log_error "✗ Authentication endpoint failed"
        return 1
    fi
    
    # Test API documentation
    if curl -f -s "$BACKEND_URL/api/schema/" > /dev/null; then
        log_info "✓ API documentation accessible"
    else
        log_error "✗ API documentation failed"
        return 1
    fi
}

# Test frontend endpoints
test_frontend_endpoints() {
    log_info "Testing frontend endpoints..."
    
    # Test main page
    if curl -f -s "$FRONTEND_URL/" > /dev/null; then
        log_info "✓ Main page accessible"
    else
        log_error "✗ Main page failed"
        return 1
    fi
    
    # Test health endpoint
    if curl -f -s "$FRONTEND_URL/health/" > /dev/null; then
        log_info "✓ Frontend health endpoint working"
    else
        log_error "✗ Frontend health endpoint failed"
        return 1
    fi
    
    # Test static assets
    if curl -f -s "$FRONTEND_URL/static/css/main.css" > /dev/null; then
        log_info "✓ Static assets accessible"
    else
        log_error "✗ Static assets failed"
        return 1
    fi
}

# Test database connectivity
test_database() {
    log_info "Testing database connectivity..."
    
    # Test database connection through API
    DB_STATUS=$(curl -s "$BACKEND_URL/health/" | jq -r '.checks.database')
    
    if [ "$DB_STATUS" = "healthy" ]; then
        log_info "✓ Database connectivity working"
    else
        log_error "✗ Database connectivity failed"
        return 1
    fi
}

# Test cache connectivity
test_cache() {
    log_info "Testing cache connectivity..."
    
    # Test cache connection through API
    CACHE_STATUS=$(curl -s "$BACKEND_URL/health/" | jq -r '.checks.cache')
    
    if [ "$CACHE_STATUS" = "healthy" ]; then
        log_info "✓ Cache connectivity working"
    else
        log_error "✗ Cache connectivity failed"
        return 1
    fi
}

# Test performance
test_performance() {
    log_info "Testing performance..."
    
    # Test response time
    RESPONSE_TIME=$(curl -w "%{time_total}" -o /dev/null -s "$BACKEND_URL/health/")
    
    if (( $(echo "$RESPONSE_TIME < 1.0" | bc -l) )); then
        log_info "✓ Response time acceptable: ${RESPONSE_TIME}s"
    else
        log_warn "⚠ Response time slow: ${RESPONSE_TIME}s"
    fi
}

# Main smoke test function
main() {
    log_info "Starting smoke tests for $ENVIRONMENT environment"
    
    get_service_urls
    
    # Wait for services to be ready
    log_info "Waiting for services to be ready..."
    sleep 10
    
    # Run tests
    test_api_endpoints && \
    test_frontend_endpoints && \
    test_database && \
    test_cache && \
    test_performance
    
    if [ $? -eq 0 ]; then
        log_info "All smoke tests passed"
        exit 0
    else
        log_error "Smoke tests failed"
        exit 1
    fi
}

# Run main function
main "$@"
```

### **4. Integration Checklist**

#### **Deployment Pipeline Integration**
- [ ] **CI/CD Pipeline**: Complete CI/CD pipeline implemented
- [ ] **Code Quality**: Code quality checks automated
- [ ] **Security Scanning**: Security scanning automated
- [ ] **Testing Automation**: Automated testing implemented
- [ ] **Build Automation**: Automated build process
- [ ] **Deployment Automation**: Automated deployment process
- [ ] **Rollback Strategy**: Rollback procedures implemented
- [ ] **Monitoring Integration**: Deployment monitoring

### **5. References**

- **GitHub Actions**: [https://docs.github.com/en/actions](https://docs.github.com/en/actions)
- **Argo Rollouts**: [https://argoproj.github.io/argo-rollouts/](https://argoproj.github.io/argo-rollouts/)
- **Kubernetes Deployment**: [https://kubernetes.io/docs/concepts/workloads/controllers/deployment/](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)
- **Docker Build**: [https://docs.docker.com/engine/reference/commandline/build/](https://docs.docker.com/engine/reference/commandline/build/) 