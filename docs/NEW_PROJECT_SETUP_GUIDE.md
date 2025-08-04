# New Project Setup Guide
## Complete Multi-Tenant SaaS Project Foundation

### Overview

This document provides complete instructions for setting up a new multi-tenant SaaS application from scratch. It covers the foundational setup required before implementing any specific features.

**⚠️ IMPORTANT: This is documentation for a NEW PROJECT that has NOT been started yet. All features listed are implementation tasks, not completed features.**

**📚 Related Documentation:**
- `phases/PHASE_1_FOUNDATION.md` - Phase 1 implementation
- `phases/PHASE_1_REVIEW_ENHANCEMENT.md` - Phase 1 review enhancement
- `implementation/PHASES_IMPLEMENTATION_CORE.md` - Core implementation guide
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview

### **🎯 Prerequisites**

#### **System Requirements**
- Python 3.9+ installed
- Node.js 18+ installed
- PostgreSQL 13+ installed
- Git installed
- Code editor (VS Code recommended)

#### **Development Environment**
- Operating System: macOS, Linux, or Windows
- Memory: 8GB+ RAM recommended
- Storage: 10GB+ free space
- Network: Stable internet connection

### **📁 Project Structure Setup**

#### **1. Create Project Directory**
```bash
mkdir my-saas-project
cd my-saas-project
mkdir backend frontend docs
```

#### **2. Initialize Git Repository**
```bash
git init
# Create .gitignore with Python, Node.js, Django, Next.js exclusions
git add .
git commit -m "Initial project structure"
```

### **🔧 Backend Setup**

#### **1. Python Environment**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install --upgrade pip
```

#### **2. Install Core Dependencies**
```bash
# Core packages
pip install django==4.2.7 djangorestframework==3.14.0 django-tenants==3.5.0
pip install django-guardian==2.4.0 psycopg2-binary==2.9.7 redis==4.6.0
pip install django-cors-headers==4.3.0 django-allauth==0.54.0 drf-spectacular==0.26.5
pip install celery==5.3.4 django-celery-beat==2.5.0 django-celery-results==2.5.1

# Development packages
pip install pytest==7.4.3 pytest-django==4.7.0 pytest-cov==4.1.0
pip install black==23.11.0 flake8==6.1.0 isort==5.12.0
```

#### **3. Create Django Project**
```bash
django-admin startproject core .
python manage.py startapp tenants
python manage.py startapp superadmin
python manage.py startapp app_main
```

#### **4. Database Setup**
```bash
createdb saas_db
python manage.py makemigrations
python manage.py migrate
```

### **🎨 Frontend Setup**

#### **1. Create Next.js Project**
```bash
cd ../frontend
npx create-next-app@latest . --typescript --tailwind --eslint --app --src-dir --import-alias "@/*"

# Install additional dependencies
npm install axios react-hook-form @hookform/resolvers zod
npm install @headlessui/react @heroicons/react clsx tailwind-merge
npm install @tanstack/react-query react-hot-toast next-auth
npm install --save-dev @testing-library/react @testing-library/jest-dom jest jest-environment-jsdom playwright
```

#### **2. Configure TypeScript**
```bash
# Create tsconfig.json with strict settings and path mapping
# Base URL: ".", Paths: "@/*": ["./src/*"]
```

### **🔐 Environment Configuration**

#### **1. Backend Environment (.env)**
```bash
DEBUG=True
SECRET_KEY=your-secret-key-here
DATABASE_URL=postgresql://postgres:password@localhost:5432/saas_db
REDIS_URL=redis://localhost:6379/0
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:3000
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

#### **2. Frontend Environment (.env.local)**
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000/api
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-nextauth-secret-here
```

### **🧪 Testing Setup**

#### **1. Backend Testing**
```bash
cd ../backend
# Create pytest.ini with Django settings and coverage
mkdir -p tests/{unit,integration,e2e}
touch tests/__init__.py tests/unit/__init__.py tests/integration/__init__.py tests/e2e/__init__.py
```

#### **2. Frontend Testing**
```bash
cd ../frontend
# Configure Jest with Next.js and DOM environment
# Create jest.setup.js with @testing-library/jest-dom
npx playwright install
```

### **📦 Package Management**

#### **1. Backend Requirements**
```bash
cd ../backend
pip freeze > requirements.txt
# Create requirements-dev.txt with development dependencies
```

#### **2. Frontend Package.json**
```bash
cd ../frontend
# Update package.json with scripts: dev, build, start, lint, test, test:watch, test:coverage, test:e2e, test:e2e:ui
```

### **🚀 Development Scripts**

#### **1. Backend Scripts**
```bash
cd ../backend
# Create scripts/dev.sh - Django development server
# Create scripts/test.sh - pytest execution
# Create scripts/lint.sh - black, isort, flake8
chmod +x scripts/*.sh
```

#### **2. Frontend Scripts**
```bash
cd ../frontend
# Create scripts/dev.sh - Next.js development server
# Create scripts/test.sh - npm test execution
# Create scripts/lint.sh - npm lint execution
chmod +x scripts/*.sh
```

### **📋 Verification Checklist**

#### **Backend Verification**
- [ ] Python virtual environment created and activated
- [ ] All dependencies installed successfully
- [ ] Django project created without errors
- [ ] Database migrations applied successfully
- [ ] Development server starts without errors
- [ ] Tests run successfully
- [ ] Code linting passes

#### **Frontend Verification**
- [ ] Next.js project created successfully
- [ ] All dependencies installed without errors
- [ ] TypeScript configuration working
- [ ] Development server starts without errors
- [ ] Tests run successfully
- [ ] Code linting passes
- [ ] Playwright installed and configured

#### **Project Verification**
- [ ] Git repository initialized
- [ ] .gitignore files created
- [ ] Environment files configured
- [ ] Project structure organized
- [ ] Documentation files created
- [ ] Cross-references updated

### **🎯 Next Steps**

After completing this setup, proceed to:
1. **Phase 1: Project Foundation** - Detailed implementation
2. **Phase 2: Backend Core Configuration** - Multi-tenancy setup
3. **Phase 3: Authentication System** - User authentication
4. **Phase 4: RBAC System** - Role-based access control

### **📚 Cross-Reference Documentation**

This document references and is referenced by:
- `phases/PHASE_1_FOUNDATION.md` - Phase 1 implementation
- `phases/PHASE_1_REVIEW_ENHANCEMENT.md` - Phase 1 review enhancement
- `implementation/PHASES_IMPLEMENTATION_CORE.md` - Core implementation guide
- `PHASES_IMPLEMENTATION_OVERVIEW.md` - Complete phases overview
- `IMPLEMENTATION_ORDER_GUIDE.md` - Implementation order guide 