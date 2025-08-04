# Phase 1: Setup Commands
## Essential Commands for Project Foundation

### Overview

This document provides essential setup commands for Phase 1 project foundation, optimized for AI context limits.

**📚 Related Documentation:**
- `structure.md` - Project structure
- `django_config.md` - Django configuration
- `nextjs_config.md` - Next.js configuration
- `validation.md` - Validation scripts

### **1. Project Structure Setup**

#### **Create Directory Structure**
```bash
# Create root project structure
mkdir -p DjangoTailadmin/{backend,frontend,docs,scripts}
cd DjangoTailadmin

# Backend structure
mkdir -p backend/{core,tenants,superadmin,testing}
mkdir -p backend/core/settings
mkdir -p backend/tenants/{migrations,management/commands}
mkdir -p backend/superadmin/{migrations,management/commands}
mkdir -p backend/testing/{tests,fixtures}

# Frontend structure (TailAdmin-compliant)
mkdir -p frontend/tailadmin-custom/{src,public}
mkdir -p frontend/tailadmin-custom/src/{app,components,contexts,hooks,services,types}
mkdir -p frontend/tailadmin-custom/src/app/{(admin),(auth)}
mkdir -p frontend/tailadmin-custom/src/app/(admin)/{dashboard,users,settings}
mkdir -p frontend/tailadmin-custom/src/app/(auth)/{login,register}
mkdir -p frontend/tailadmin-custom/src/components/{ui,forms,tables,charts,layout}

# Documentation structure
mkdir -p docs/{examples,phases,database,features,production,security,testing,performance,implementation,overview,summary,utility,core,additional}
mkdir -p docs/examples/{phase1,phase2,phase3,phase4,phase5,shared}

# Scripts directory
mkdir -p scripts
```

### **2. Backend Setup Commands**

#### **Django Project Setup**
```bash
# Navigate to backend
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install core dependencies
pip install --upgrade pip
pip install django==4.2.7
pip install djangorestframework==3.14.0
pip install django-tenants==3.5.0
pip install django-guardian==2.4.0
pip install psycopg2-binary==2.9.7
pip install redis==4.6.0
pip install django-cors-headers==4.3.0
pip install django-allauth==0.54.0
pip install drf-spectacular==0.26.5
pip install python-decouple==3.8
pip install pytest==7.4.3
pip install pytest-django==4.7.0
pip install factory-boy==3.3.0

# Create requirements.txt
pip freeze > requirements.txt

# Create Django project
django-admin startproject core .

# Create apps
python manage.py startapp tenants
python manage.py startapp superadmin
```

### **3. Frontend Setup Commands**

#### **Next.js with TailAdmin Setup**
```bash
# Navigate to frontend
cd ../frontend

# Create Next.js project with TailAdmin structure
npx create-next-app@latest tailadmin-custom --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --yes

# Navigate to the project
cd tailadmin-custom

# Install additional dependencies
npm install axios react-hook-form @hookform/resolvers zod
npm install @headlessui/react @heroicons/react
npm install clsx tailwind-merge react-query
npm install --save-dev @testing-library/react @testing-library/jest-dom jest jest-environment-jsdom
npm install --save-dev playwright
```

### **4. Environment Setup Commands**

#### **Create Environment Files**
```bash
# Backend environment
cat > backend/.env << 'EOF'
SECRET_KEY=your-secret-key-here-change-in-production
DEBUG=True
DB_NAME=saas_db
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
REDIS_URL=redis://localhost:6379
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
EOF

# Frontend environment
cat > frontend/tailadmin-custom/.env.local << 'EOF'
NEXT_PUBLIC_API_URL=http://localhost:8000/api
NEXT_PUBLIC_APP_NAME=Multi-Tenant SaaS
NEXT_PUBLIC_ENVIRONMENT=development
EOF
```

### **5. Git Setup Commands**

#### **Initialize Git Repository**
```bash
# Initialize git
git init

# Create .gitignore
cat > .gitignore << 'EOF'
# Django
*.log
*.pot
*.pyc
__pycache__/
local_settings.py
db.sqlite3
db.sqlite3-journal
media/
staticfiles/

# Python
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
share/python-wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# Virtual Environment
venv/
env/
ENV/
env.bak/
venv.bak/
backend/venv/
.venv/

# Node.js / Next.js
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.pnpm-debug.log*
.next/
out/
build/
.DS_Store
*.pem
.env.local
.env.development.local
.env.test.local
.env.production.local

# Frontend
frontend/tailadmin-custom/.next/
frontend/tailadmin-custom/out/
frontend/tailadmin-custom/build/
frontend/tailadmin-custom/node_modules/

# Environment Variables
.env
.env.local
.env.development
.env.test
.env.production
.env.staging

# Database
*.db
*.sqlite
*.sqlite3
postgres_data/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# Testing
.coverage
htmlcov/
.tox/
.nox/
.coverage.*
.cache
nosetests.xml
coverage.xml
*.cover
*.py,cover
.hypothesis/
.pytest_cache/
cover/
EOF

# Initial commit
git add .
git commit -m "Phase 1: Initial project structure"
```

### **6. Database Setup Commands**

#### **PostgreSQL Setup**
```bash
# Create database (if using PostgreSQL)
createdb saas_db

# Run initial migrations
cd backend
python manage.py makemigrations
python manage.py migrate
```

### **7. Development Start Commands**

#### **Start Development Servers**
```bash
# Start backend (Terminal 1)
cd backend
source venv/bin/activate
python manage.py runserver

# Start frontend (Terminal 2)
cd frontend/tailadmin-custom
npm run dev
```

### **8. Testing Setup Commands**

#### **Backend Testing**
```bash
# Run Django tests
cd backend
python manage.py test

# Run with pytest
pytest
```

#### **Frontend Testing**
```bash
# Run frontend tests
cd frontend/tailadmin-custom
npm test

# Run E2E tests
npm run test:e2e
```

### **9. Build Commands**

#### **Production Build**
```bash
# Backend build check
cd backend
python manage.py check --deploy

# Frontend build
cd frontend/tailadmin-custom
npm run build
```

### **10. Troubleshooting Commands**

#### **Common Issues**
```bash
# Virtual environment issues
python3 -m venv venv
source venv/bin/activate

# Django command not found
pip install django==4.2.7

# Node modules missing
npm install

# Database connection issues
createdb saas_db

# Permission issues
chmod +x scripts/*.sh
```

This focused file provides all essential setup commands for Phase 1 while maintaining compliance with TailAdmin requirements and our documentation guidelines. 