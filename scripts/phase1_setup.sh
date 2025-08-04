#!/bin/bash
# Phase 1: Project Foundation Setup Script
# Complete automation for Phase 1 implementation

set -e  # Exit on any error

echo "🚀 Starting Phase 1: Project Foundation Setup"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "🔍 Checking prerequisites..."

if ! command_exists python3; then
    print_error "Python 3 is not installed"
    print_info "Please install Python 3.8+ and try again"
    exit 1
fi

if ! command_exists node; then
    print_error "Node.js is not installed"
    print_info "Please install Node.js 16+ and try again"
    exit 1
fi

if ! command_exists git; then
    print_error "Git is not installed"
    print_info "Please install Git and try again"
    exit 1
fi

print_status "Prerequisites check passed"

# Create project structure
echo "📁 Creating project structure..."

# Backend structure
mkdir -p backend/{core,tenants,superadmin,testing}
mkdir -p backend/core/{settings,urls,wsgi}
mkdir -p backend/tenants/{migrations,management/commands}
mkdir -p backend/superadmin/{migrations,management/commands}
mkdir -p backend/testing/{tests,fixtures}

# Frontend structure
mkdir -p frontend/tailadmin-custom/{src,public}
mkdir -p frontend/tailadmin-custom/src/{components,contexts,hooks,services,types,utils}
mkdir -p frontend/tailadmin-custom/src/components/{ui,forms,tables,charts,layout}

# Documentation structure
mkdir -p docs/{examples,phases,database,features,production,security,testing,performance,implementation,overview,summary,utility,core,additional}
mkdir -p docs/examples/{phase1,phase2,phase3,phase4,phase5,shared}

# Scripts directory
mkdir -p scripts

print_status "Project structure created"

# Initialize git repository
echo "📦 Initializing git repository..."
git init
git add .
git commit -m "Initial project structure"

print_status "Git repository initialized"

# Backend setup
echo "🐍 Setting up Django backend..."
cd backend

# Create virtual environment
print_info "Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

print_status "Virtual environment created and activated"

# Install dependencies
print_info "Installing Python dependencies..."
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

print_status "Python dependencies installed"

# Create requirements.txt
pip freeze > requirements.txt
print_status "Requirements.txt created"

# Create Django project
print_info "Creating Django project..."
django-admin startproject core .

# Create apps
print_info "Creating Django apps..."
python manage.py startapp tenants
python manage.py startapp superadmin

print_status "Django backend setup complete"

# Frontend setup
echo "⚛️  Setting up Next.js frontend..."
cd ../frontend

# Create Next.js project
print_info "Creating Next.js project..."
npx create-next-app@latest tailadmin-custom --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --yes

cd tailadmin-custom

# Install additional dependencies
print_info "Installing additional frontend dependencies..."
npm install axios react-hook-form @hookform/resolvers zod
npm install @headlessui/react @heroicons/react
npm install clsx tailwind-merge react-query
npm install --save-dev @testing-library/react @testing-library/jest-dom jest jest-environment-jsdom
npm install --save-dev playwright

print_status "Next.js frontend setup complete"

# Return to project root
cd ../..

# Create environment files
echo "🔧 Creating environment files..."

# Backend environment file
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

# Frontend environment file
cat > frontend/tailadmin-custom/.env.local << 'EOF'
NEXT_PUBLIC_API_URL=http://localhost:8000/api
NEXT_PUBLIC_APP_NAME=Multi-Tenant SaaS
NEXT_PUBLIC_ENVIRONMENT=development
EOF

print_status "Environment files created"

# Create .gitignore
echo "📝 Creating .gitignore..."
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

print_status ".gitignore created"

# Run initial migrations
echo "🗄️  Running initial migrations..."
cd backend
python manage.py makemigrations
python manage.py migrate

print_status "Initial migrations completed"

# Test the setup
echo "🧪 Testing the setup..."
python manage.py check

if [ $? -eq 0 ]; then
    print_status "Django setup validation passed"
else
    print_error "Django setup validation failed"
    exit 1
fi

# Return to project root
cd ..

# Test frontend build
echo "🏗️  Testing frontend build..."
cd frontend/tailadmin-custom
npm run build

if [ $? -eq 0 ]; then
    print_status "Frontend build test passed"
else
    print_error "Frontend build test failed"
    exit 1
fi

cd ../..

# Final validation
echo "🔍 Running final validation..."

# Check backend
if [ -f "backend/manage.py" ]; then
    print_status "Backend setup validated"
else
    print_error "Backend setup validation failed"
    exit 1
fi

# Check frontend
if [ -f "frontend/tailadmin-custom/package.json" ]; then
    print_status "Frontend setup validated"
else
    print_error "Frontend setup validation failed"
    exit 1
fi

# Check environment files
if [ -f "backend/.env" ] && [ -f "frontend/tailadmin-custom/.env.local" ]; then
    print_status "Environment files validated"
else
    print_error "Environment files validation failed"
    exit 1
fi

# Commit all changes
echo "💾 Committing all changes..."
git add .
git commit -m "Phase 1: Complete project foundation setup"

print_status "Phase 1 setup completed successfully!"

echo ""
echo "🎉 Project foundation is ready!"
echo ""
echo "📋 Next steps:"
echo "1. Start backend: cd backend && source venv/bin/activate && python manage.py runserver"
echo "2. Start frontend: cd frontend/tailadmin-custom && npm run dev"
echo ""
echo "🌐 Services will be available at:"
echo "   Backend: http://localhost:8000"
echo "   Frontend: http://localhost:3000"
echo "   Admin: http://localhost:8000/admin"
echo ""
echo "📚 Documentation:"
echo "   - Check docs/ for complete documentation"
echo "   - Review docs/examples/phase1/ for detailed examples"
echo "   - Follow phases/PHASE_2_BACKEND.md for next phase"
echo ""
echo "🔧 Development commands:"
echo "   Backend tests: cd backend && python manage.py test"
echo "   Frontend tests: cd frontend/tailadmin-custom && npm test"
echo "   Frontend e2e: cd frontend/tailadmin-custom && npm run test:e2e"
echo ""
print_warning "⚠️  Remember to change the SECRET_KEY in production!"
print_warning "⚠️  Update database credentials in backend/.env"
print_warning "⚠️  Configure your database before proceeding to Phase 2"
echo ""
print_status "Phase 1 setup completed successfully! 🚀" 