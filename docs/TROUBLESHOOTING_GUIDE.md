# Troubleshooting Guide
## Common Issues and Solutions for Multi-Tenant SaaS Development

### 1. Django Tenants Routing Issues

#### Problem: "No tenant for hostname" Error
**Symptoms:**
- API endpoints return 404 with "No tenant for hostname" error
- Authentication endpoints not accessible
- Superadmin dashboard not loading

**Root Cause:**
Django Tenants middleware is intercepting all requests and trying to find a tenant for every hostname.

**Solution:**
```python
# backend/core/middleware.py
class CustomTenantMiddleware(TenantMainMiddleware):
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.public_urlconf = getattr(settings, 'PUBLIC_SCHEMA_URLCONF', settings.ROOT_URLCONF)
        
        # Define paths that should always use public schema (no tenant)
        self.public_paths = [
            '/auth/login/',
            '/auth/user/',
            '/api/auth/login/',
            '/api/auth/user/',
            '/api/auth/',
            '/api/superadmin/',
            '/test-api/',
            '/admin/',
        ]
    
    def process_request(self, request):
        path = request.path_info.lstrip('/')
        
        for public_path in self.public_paths:
            if path.startswith(public_path.lstrip('/')):
                request.tenant = None
                request.urlconf = self.public_urlconf
                return None
        
        return super().process_request(request)
```

**Verification:**
```bash
# Test authentication endpoint
curl -X POST -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' \
  http://127.0.0.1:8000/auth/login/
```

### 2. Database Migration Issues

#### Problem: "function clone_schema does not exist"
**Symptoms:**
- Migration fails with PostgreSQL function error
- Tenant creation fails

**Root Cause:**
Missing PostgreSQL extension required by django-tenants.

**Solution:**
```sql
-- Connect to PostgreSQL and run:
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

**Alternative Solution (Bypass schema creation):**
```python
# backend/superadmin/management/commands/create_simple_test_data.py
# Use direct model creation instead of relying on django-tenants schema creation
with schema_context('public'):
    tenant = Client.objects.create(
        name=f'Test Company {i}',
        schema_name=f'test_company_{i}',
        paid_until=timezone.now().date() + timezone.timedelta(days=30),
        on_trial=True
    )
```

### 3. Authentication Token Issues

#### Problem: "Invalid token header" Error
**Symptoms:**
- Frontend shows "Invalid token" error
- API calls fail with 401 Unauthorized

**Root Cause:**
Token not properly stored or sent in requests.

**Solution:**
```typescript
// frontend/tailadmin-custom/src/services/api.ts
private getAuthHeaders(): Record<string, string> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };

  if (this.accessToken) {
    headers['Authorization'] = `Token ${this.accessToken}`;
  }

  return headers;
}

private saveTokens(access: string): void {
  if (typeof window !== 'undefined') {
    localStorage.setItem('access_token', access);
  }
  this.accessToken = access;
}
```

**Verification:**
```bash
# Test with valid token
curl -H "Authorization: Token YOUR_TOKEN_HERE" \
  http://127.0.0.1:8000/api/superadmin/dashboard/stats/
```

### 4. CORS Issues

#### Problem: CORS Policy Errors
**Symptoms:**
- Frontend can't connect to backend API
- Browser console shows CORS errors

**Solution:**
```python
# backend/core/settings/base.py
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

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

### 5. Frontend Data Loading Issues

#### Problem: "tenants.filter is not a function"
**Symptoms:**
- Frontend shows runtime errors
- Data not displaying properly

**Root Cause:**
API response format doesn't match expected structure.

**Solution:**
```typescript
// frontend/tailadmin-custom/src/app/(admin)/superadmin/tenants/page.tsx
useEffect(() => {
  const fetchTenants = async () => {
    try {
      setLoading(true);
      const response = await apiService.getTenants();
      
      if (response.data && Array.isArray(response.data)) {
        setTenants(response.data);
      } else {
        setTenants([]);
        setError('Invalid response format');
      }
    } catch (err) {
      setError('Failed to load tenants');
      setTenants([]);
    } finally {
      setLoading(false);
    }
  };

  fetchTenants();
}, []);
```

### 6. Permission System Issues

#### Problem: "Cannot resolve keyword 'roles' into field"
**Symptoms:**
- API views fail with FieldError
- Permission queries fail

**Root Cause:**
Model relationships not properly defined or queried.

**Solution:**
```python
# backend/superadmin/views.py
def get_queryset(self):
    """Get queryset with public schema context."""
    with schema_context('public'):
        queryset = TenantUser.objects.all()
        
        # Don't use Count('roles') if roles field doesn't exist
        # Use proper relationship queries
        return queryset
```

### 7. Schema Context Issues

#### Problem: Views not accessing correct schema
**Symptoms:**
- Data from wrong tenant showing
- Public schema data not accessible

**Solution:**
```python
# backend/superadmin/views.py
@action(detail=False, methods=['get'])
def stats(self, request):
    """Get dashboard statistics."""
    try {
        with schema_context('public'):
            total_tenants = Client.objects.count()
            active_tenants = Client.objects.filter(
                Q(on_trial=True) | Q(paid_until__gte=timezone.now().date())
            ).count()
            # ... rest of the code
    except Exception as e:
        return Response({
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
```

### 8. Frontend Build Issues

#### Problem: Next.js build failures
**Symptoms:**
- `npm run build` fails
- TypeScript compilation errors

**Solution:**
```bash
# Clear Next.js cache
rm -rf .next
rm -rf node_modules/.cache

# Reinstall dependencies
npm install

# Run build again
npm run build
```

### 9. Testing Issues

#### Problem: Jest tests failing
**Symptoms:**
- `npm test` shows errors
- API service methods not found

**Solution:**
```javascript
// frontend/tailadmin-custom/jest.setup.js
import '@testing-library/jest-dom';

// Mock IntersectionObserver
global.IntersectionObserver = class IntersectionObserver {
  constructor() {}
  observe() {}
  unobserve() {}
  disconnect() {}
};

// Mock ResizeObserver
global.ResizeObserver = class ResizeObserver {
  constructor() {}
  observe() {}
  unobserve() {}
  disconnect() {}
};
```

### 10. Development Server Issues

#### Problem: Server not starting
**Symptoms:**
- `python manage.py runserver` fails
- Port already in use

**Solution:**
```bash
# Kill existing processes
pkill -f "python manage.py runserver"
pkill -f "npm run dev"

# Wait a moment
sleep 2

# Start servers
cd backend && python manage.py runserver &
cd ../frontend/tailadmin-custom && npm run dev &
```

### 11. Database Connection Issues

#### Problem: PostgreSQL connection failed
**Symptoms:**
- Django can't connect to database
- Migration commands fail

**Solution:**
```bash
# Check PostgreSQL status
brew services list | grep postgresql

# Start PostgreSQL if not running
brew services start postgresql

# Create database if it doesn't exist
createdb django_base1

# Test connection
psql -d django_base1 -c "SELECT 1;"
```

### 12. Redis Connection Issues

#### Problem: Redis connection failed
**Symptoms:**
- Caching not working
- Celery tasks fail

**Solution:**
```bash
# Check Redis status
brew services list | grep redis

# Start Redis if not running
brew services start redis

# Test Redis connection
redis-cli ping
```

### 13. Environment Variable Issues

#### Problem: Environment variables not loaded
**Symptoms:**
- API URLs not working
- Configuration errors

**Solution:**
```bash
# Create .env.local for frontend
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > frontend/tailadmin-custom/.env.local

# Create .env for backend
echo "DEBUG=True" > backend/.env
echo "SECRET_KEY=your-secret-key-here" >> backend/.env
echo "DATABASE_URL=postgresql://user:password@localhost:5432/dbname" >> backend/.env
```

### 14. API Response Format Issues

#### Problem: Frontend expecting different data format
**Symptoms:**
- Data not displaying correctly
- Property name mismatches

**Solution:**
```python
# backend/superadmin/serializers.py
class SuperadminTenantSerializer(serializers.ModelSerializer):
    user_count = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(source='created_on')
    
    class Meta:
        model = Client
        fields = ['id', 'name', 'schema_name', 'user_count', 'created_at', 'on_trial', 'paid_until']
    
    def get_user_count(self, obj):
        return TenantUser.objects.filter(tenant=obj).count()
```

### 15. Frontend Authentication Issues

#### Problem: Login not working
**Symptoms:**
- Login form submits but no response
- User not redirected after login

**Solution:**
```typescript
// frontend/tailadmin-custom/src/contexts/AuthContext.tsx
const login = async (username: string, password: string): Promise<boolean> => {
  try {
    setError(null);
    const response = await apiService.login({ username, password });
    
    if (response.data) {
      await refreshUser();
      return true;
    } else {
      setError(response.error || 'Login failed');
      return false;
    }
  } catch (error) {
    setError('Login failed');
    return false;
  }
};
```

### Debugging Commands

#### Backend Debugging
```bash
# Check Django settings
python manage.py check

# Test database connection
python manage.py dbshell

# List all URLs
python manage.py show_urls

# Check migrations
python manage.py showmigrations
```

#### Frontend Debugging
```bash
# Check Next.js configuration
npm run lint

# Check TypeScript compilation
npx tsc --noEmit

# Check bundle size
npm run build -- --analyze
```

#### API Testing
```bash
# Test authentication
curl -X POST -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' \
  http://127.0.0.1:8000/auth/login/

# Test dashboard stats
curl -H "Authorization: Token YOUR_TOKEN" \
  http://127.0.0.1:8000/api/superadmin/dashboard/stats/

# Test tenants list
curl -H "Authorization: Token YOUR_TOKEN" \
  http://127.0.0.1:8000/api/superadmin/tenants/
```

### Performance Optimization

#### Database Optimization
```python
# Use select_related and prefetch_related
queryset = Client.objects.select_related('domain').prefetch_related('users')

# Use database indexes
class Client(TenantMixin):
    name = models.CharField(max_length=100, db_index=True)
    created_on = models.DateField(auto_now_add=True, db_index=True)
```

#### Frontend Optimization
```typescript
// Use React.memo for expensive components
const ExpensiveComponent = React.memo(({ data }) => {
  return <div>{/* component content */}</div>;
});

// Use useMemo for expensive calculations
const expensiveValue = useMemo(() => {
  return computeExpensiveValue(data);
}, [data]);
```

This troubleshooting guide covers the most common issues encountered during development and provides practical solutions for each problem. 