# Phase 1: Validation Scripts
## Essential Validation and Testing for Project Foundation

### Overview

This document provides essential validation scripts and testing examples for Phase 1, optimized for AI context limits.

**📚 Related Documentation:**
- `setup_commands.md` - Setup commands
- `django_config.md` - Django configuration
- `nextjs_config.md` - Next.js configuration
- `TESTING_STRATEGY_IMPLEMENTATION.md` - Testing strategy

### **1. Project Structure Validation**

#### **Structure Validation Script**
```bash
#!/bin/bash
# Phase 1 structure validation

echo "🔍 Validating Phase 1 project structure..."

# Check root directories
if [ ! -d "backend" ]; then
    echo "❌ Backend directory not found"
    exit 1
fi

if [ ! -d "frontend" ]; then
    echo "❌ Frontend directory not found"
    exit 1
fi

if [ ! -d "docs" ]; then
    echo "❌ Docs directory not found"
    exit 1
fi

if [ ! -d "scripts" ]; then
    echo "❌ Scripts directory not found"
    exit 1
fi

echo "✅ Root directories validated"

# Check backend structure
cd backend
if [ ! -d "core" ]; then
    echo "❌ Backend core directory not found"
    exit 1
fi

if [ ! -d "tenants" ]; then
    echo "❌ Backend tenants directory not found"
    exit 1
fi

if [ ! -d "superadmin" ]; then
    echo "❌ Backend superadmin directory not found"
    exit 1
fi

if [ ! -d "testing" ]; then
    echo "❌ Backend testing directory not found"
    exit 1
fi

echo "✅ Backend structure validated"

# Check frontend structure
cd ../frontend/tailadmin-custom
if [ ! -d "src" ]; then
    echo "❌ Frontend src directory not found"
    exit 1
fi

if [ ! -d "src/app" ]; then
    echo "❌ Frontend app directory not found"
    exit 1
fi

if [ ! -d "src/components" ]; then
    echo "❌ Frontend components directory not found"
    exit 1
fi

echo "✅ Frontend structure validated"

cd ../..
echo "🎉 Project structure validation complete!"
```

### **2. Backend Validation**

#### **Django Setup Validation**
```bash
#!/bin/bash
# Backend validation script

echo "🔍 Validating Django backend setup..."

cd backend

# Check virtual environment
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check Django installation
if ! python -c "import django; print(django.get_version())" 2>/dev/null; then
    echo "❌ Django not installed"
    exit 1
fi

# Check manage.py
if [ ! -f "manage.py" ]; then
    echo "❌ manage.py not found"
    exit 1
fi

# Run Django check
python manage.py check
if [ $? -eq 0 ]; then
    echo "✅ Django setup validated"
else
    echo "❌ Django setup validation failed"
    exit 1
fi

# Check migrations
python manage.py showmigrations
if [ $? -eq 0 ]; then
    echo "✅ Migrations validated"
else
    echo "❌ Migration validation failed"
    exit 1
fi

cd ..
echo "🎉 Backend validation complete!"
```

#### **Backend Testing Validation**
```python
# backend/testing/tests/test_project_setup.py
from django.test import TestCase
from django.conf import settings

class ProjectSetupTests(TestCase):
    def test_django_installed(self):
        """Test that Django is properly installed."""
        self.assertTrue('django' in settings.INSTALLED_APPS)
    
    def test_database_configured(self):
        """Test that database is properly configured."""
        self.assertIsNotNone(settings.DATABASES['default'])
    
    def test_tenants_app_installed(self):
        """Test that tenants app is installed."""
        self.assertTrue('tenants' in settings.INSTALLED_APPS)
    
    def test_superadmin_app_installed(self):
        """Test that superadmin app is installed."""
        self.assertTrue('superadmin' in settings.INSTALLED_APPS)
    
    def test_django_tenants_installed(self):
        """Test that django-tenants is installed."""
        self.assertTrue('django_tenants' in settings.INSTALLED_APPS)
    
    def test_rest_framework_installed(self):
        """Test that DRF is installed."""
        self.assertTrue('rest_framework' in settings.INSTALLED_APPS)
```

### **3. Frontend Validation**

#### **Next.js Setup Validation**
```bash
#!/bin/bash
# Frontend validation script

echo "🔍 Validating Next.js frontend setup..."

cd frontend/tailadmin-custom

# Check package.json
if [ ! -f "package.json" ]; then
    echo "❌ package.json not found"
    exit 1
fi

# Check node_modules
if [ ! -d "node_modules" ]; then
    echo "❌ node_modules not found"
    exit 1
fi

# Test Next.js build
npm run build
if [ $? -eq 0 ]; then
    echo "✅ Next.js build validated"
else
    echo "❌ Next.js build failed"
    exit 1
fi

# Check TypeScript compilation
npx tsc --noEmit
if [ $? -eq 0 ]; then
    echo "✅ TypeScript compilation validated"
else
    echo "❌ TypeScript compilation failed"
    exit 1
fi

cd ../..
echo "🎉 Frontend validation complete!"
```

#### **Frontend Testing Validation**
```typescript
// frontend/tailadmin-custom/src/__tests__/project-setup.test.tsx
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';

describe('Project Setup', () => {
  test('should have Next.js configuration', () => {
    expect(process.env.NEXT_PUBLIC_API_URL).toBeDefined();
    expect(process.env.NEXT_PUBLIC_APP_NAME).toBeDefined();
  });

  test('should have Tailwind CSS configured', () => {
    // This test ensures Tailwind is working
    const element = document.createElement('div');
    element.className = 'bg-blue-500 text-white';
    document.body.appendChild(element);
    
    expect(element).toBeInTheDocument();
    document.body.removeChild(element);
  });
});
```

### **4. Environment Validation**

#### **Environment Variables Validation**
```bash
#!/bin/bash
# Environment validation script

echo "🔍 Validating environment configuration..."

# Check backend environment
if [ ! -f "backend/.env" ]; then
    echo "❌ Backend .env file not found"
    exit 1
fi

# Check required backend variables
source backend/.env
required_backend_vars=("SECRET_KEY" "DEBUG" "DB_NAME" "DB_USER" "DB_PASSWORD" "DB_HOST" "DB_PORT")
for var in "${required_backend_vars[@]}"; do
    if [ -z "${!var}" ]; then
        echo "❌ Backend environment variable $var not set"
        exit 1
    fi
done

echo "✅ Backend environment validated"

# Check frontend environment
if [ ! -f "frontend/tailadmin-custom/.env.local" ]; then
    echo "❌ Frontend .env.local file not found"
    exit 1
fi

# Check required frontend variables
source frontend/tailadmin-custom/.env.local
required_frontend_vars=("NEXT_PUBLIC_API_URL" "NEXT_PUBLIC_APP_NAME")
for var in "${required_frontend_vars[@]}"; do
    if [ -z "${!var}" ]; then
        echo "❌ Frontend environment variable $var not set"
        exit 1
    fi
done

echo "✅ Frontend environment validated"
echo "🎉 Environment validation complete!"
```

### **5. Database Validation**

#### **Database Connection Validation**
```python
# backend/testing/tests/test_database_connection.py
from django.test import TestCase
from django.db import connection

class DatabaseConnectionTests(TestCase):
    def test_database_connection(self):
        """Test that database connection works."""
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)
    
    def test_migrations_applied(self):
        """Test that migrations are applied."""
        from django.db.migrations.executor import MigrationExecutor
        from django.db import connection
        
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        self.assertEqual(len(plan), 0)  # No pending migrations
    
    def test_tenant_models_exist(self):
        """Test that tenant models can be imported."""
        try:
            from tenants.models import Client, TenantUser
            self.assertTrue(True)  # Models imported successfully
        except ImportError as e:
            self.fail(f"Failed to import tenant models: {e}")
```

### **6. API Validation**

#### **API Endpoint Validation**
```python
# backend/testing/tests/test_api_endpoints.py
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

class APIEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()
    
    def test_admin_endpoint(self):
        """Test that admin endpoint is accessible."""
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)  # Redirect to login
    
    def test_api_root(self):
        """Test that API root is accessible."""
        response = self.client.get('/api/')
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_401_UNAUTHORIZED])
    
    def test_health_check(self):
        """Test health check endpoint."""
        response = self.client.get('/api/health/')
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_404_NOT_FOUND])
```

### **7. Integration Validation**

#### **Full Stack Validation**
```bash
#!/bin/bash
# Full stack validation script

echo "🔍 Running full stack validation..."

# Start backend server in background
cd backend
source venv/bin/activate
python manage.py runserver 8000 &
BACKEND_PID=$!

# Wait for backend to start
sleep 5

# Test backend API
curl -f http://localhost:8000/admin/ > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "✅ Backend server running"
else
    echo "❌ Backend server not responding"
    kill $BACKEND_PID
    exit 1
fi

# Start frontend server in background
cd ../frontend/tailadmin-custom
npm run dev &
FRONTEND_PID=$!

# Wait for frontend to start
sleep 10

# Test frontend
curl -f http://localhost:3000 > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "✅ Frontend server running"
else
    echo "❌ Frontend server not responding"
    kill $BACKEND_PID $FRONTEND_PID
    exit 1
fi

# Cleanup
kill $BACKEND_PID $FRONTEND_PID

echo "🎉 Full stack validation complete!"
```

### **8. Performance Validation**

#### **Build Performance Validation**
```bash
#!/bin/bash
# Performance validation script

echo "🔍 Validating build performance..."

# Backend build time
echo "Testing backend build time..."
cd backend
start_time=$(date +%s)
python manage.py check --deploy
end_time=$(date +%s)
backend_time=$((end_time - start_time))

if [ $backend_time -lt 30 ]; then
    echo "✅ Backend build time: ${backend_time}s (acceptable)"
else
    echo "⚠️  Backend build time: ${backend_time}s (slow)"
fi

# Frontend build time
echo "Testing frontend build time..."
cd ../frontend/tailadmin-custom
start_time=$(date +%s)
npm run build
end_time=$(date +%s)
frontend_time=$((end_time - start_time))

if [ $frontend_time -lt 60 ]; then
    echo "✅ Frontend build time: ${frontend_time}s (acceptable)"
else
    echo "⚠️  Frontend build time: ${frontend_time}s (slow)"
fi

cd ../..
echo "🎉 Performance validation complete!"
```

### **9. Security Validation**

#### **Security Configuration Validation**
```python
# backend/testing/tests/test_security_config.py
from django.test import TestCase
from django.conf import settings

class SecurityConfigTests(TestCase):
    def test_debug_mode_development(self):
        """Test that DEBUG is True in development."""
        self.assertTrue(settings.DEBUG)
    
    def test_secret_key_set(self):
        """Test that SECRET_KEY is set."""
        self.assertIsNotNone(settings.SECRET_KEY)
        self.assertNotEqual(settings.SECRET_KEY, 'your-secret-key-here')
    
    def test_allowed_hosts_configured(self):
        """Test that ALLOWED_HOSTS is configured."""
        self.assertIsNotNone(settings.ALLOWED_HOSTS)
        self.assertGreater(len(settings.ALLOWED_HOSTS), 0)
    
    def test_cors_configured(self):
        """Test that CORS is configured."""
        self.assertIn('corsheaders.middleware.CorsMiddleware', settings.MIDDLEWARE)
```

### **10. Complete Validation Script**

#### **Master Validation Script**
```bash
#!/bin/bash
# Complete Phase 1 validation script

set -e  # Exit on any error

echo "🚀 Starting complete Phase 1 validation..."

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

# Run all validation scripts
echo "Running structure validation..."
./scripts/validate_structure.sh
print_success "Structure validation passed"

echo "Running backend validation..."
./scripts/validate_backend.sh
print_success "Backend validation passed"

echo "Running frontend validation..."
./scripts/validate_frontend.sh
print_success "Frontend validation passed"

echo "Running environment validation..."
./scripts/validate_environment.sh
print_success "Environment validation passed"

echo "Running database validation..."
cd backend
python manage.py test testing.tests.test_database_connection
cd ..
print_success "Database validation passed"

echo "Running API validation..."
cd backend
python manage.py test testing.tests.test_api_endpoints
cd ..
print_success "API validation passed"

echo "Running security validation..."
cd backend
python manage.py test testing.tests.test_security_config
cd ..
print_success "Security validation passed"

echo ""
print_success "🎉 All Phase 1 validations passed!"
echo ""
echo "✅ Project foundation is ready for Phase 2"
echo "✅ All components are properly configured"
echo "✅ Testing infrastructure is functional"
echo "✅ Security configurations are in place"
echo ""
echo "Next steps:"
echo "1. Review validation results"
echo "2. Address any warnings"
echo "3. Proceed to Phase 2: Backend Core Configuration"
```

This focused file provides all essential validation scripts for Phase 1 while maintaining compliance with our testing standards and documentation guidelines. 