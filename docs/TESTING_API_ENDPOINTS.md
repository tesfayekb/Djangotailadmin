# Testing Dashboard API Endpoints
## Backend API Implementation for Testing Management

### Overview

This document outlines the API endpoints needed for the superadmin testing dashboard to manage test execution, monitoring, and reporting.

### API Endpoints

#### **1. Test Categories Management**

**GET `/api/testing/categories/`**
```python
# backend/testing/api_views.py
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from .dashboard.models import TestCategory, TestSuite, TestResult
from .serializers import TestCategorySerializer, TestSuiteSerializer, TestResultSerializer

class TestCategoryViewSet(viewsets.ModelViewSet):
    queryset = TestCategory.objects.all()
    serializer_class = TestCategorySerializer
    
    @action(detail=True, methods=['post'])
    def run_all_tests(self, request, pk=None):
        """Run all tests in a category."""
        category = self.get_object()
        test_suites = TestSuite.objects.filter(category=category, is_active=True)
        
        results = []
        for test_suite in test_suites:
            result = self.run_single_test(test_suite.id)
            results.append(result)
        
        return Response({
            'category': category.name,
            'total_tests': len(test_suites),
            'results': results
        })
    
    def run_single_test(self, test_suite_id):
        """Run a single test suite."""
        from .runner import TestRunner
        runner = TestRunner()
        return runner.run_test_suite(test_suite_id)
```

**Response:**
```json
{
  "id": 1,
  "name": "Authentication & Authorization",
  "description": "Tests for user authentication and permission systems",
  "priority": 1,
  "is_active": true,
  "test_suites_count": 5
}
```

#### **2. Test Suites Management**

**GET `/api/testing/suites/`**
```python
class TestSuiteViewSet(viewsets.ModelViewSet):
    queryset = TestSuite.objects.all()
    serializer_class = TestSuiteSerializer
    
    @action(detail=True, methods=['post'])
    def run_test(self, request, pk=None):
        """Run a specific test suite."""
        test_suite = self.get_object()
        result = self.run_single_test(test_suite.id)
        
        return Response({
            'test_suite': test_suite.name,
            'result': result
        })
    
    def run_single_test(self, test_suite_id):
        """Run a single test suite."""
        from .runner import TestRunner
        runner = TestRunner()
        return runner.run_test_suite(test_suite_id)
```

**Response:**
```json
{
  "id": 1,
  "category": 1,
  "name": "User Login Test",
  "description": "Test user login functionality",
  "test_type": "unit",
  "file_path": "backend/testing/tests/test_authentication.py",
  "function_name": "test_user_login",
  "is_active": true,
  "last_run": "2024-01-15T10:30:00Z",
  "last_status": "pass"
}
```

#### **3. Test Results Management**

**GET `/api/testing/results/`**
```python
class TestResultViewSet(viewsets.ModelViewSet):
    queryset = TestResult.objects.all()
    serializer_class = TestResultSerializer
    
    def get_queryset(self):
        """Filter results by test suite or date range."""
        queryset = TestResult.objects.all()
        
        test_suite = self.request.query_params.get('test_suite')
        if test_suite:
            queryset = queryset.filter(test_suite=test_suite)
        
        status = self.request.query_params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-started_at')
```

**Response:**
```json
{
  "id": 1,
  "test_suite": 1,
  "started_at": "2024-01-15T10:30:00Z",
  "completed_at": "2024-01-15T10:30:05Z",
  "status": "pass",
  "execution_time": 5.2,
  "error_message": "",
  "stack_trace": ""
}
```

#### **4. Bulk Test Execution**

**POST `/api/testing/run-all/`**
```python
@api_view(['POST'])
def run_all_tests(request):
    """Run all active tests in the system."""
    from .runner import TestRunner
    
    runner = TestRunner()
    active_tests = TestSuite.objects.filter(is_active=True)
    
    results = []
    for test_suite in active_tests:
        result = runner.run_test_suite(test_suite.id)
        results.append({
            'test_suite': test_suite.name,
            'result': result
        })
    
    return Response({
        'total_tests': len(active_tests),
        'results': results
    })
```

**Response:**
```json
{
  "total_tests": 25,
  "results": [
    {
      "test_suite": "User Login Test",
      "result": {
        "status": "pass",
        "execution_time": 5.2
      }
    },
    {
      "test_suite": "Permission Check Test",
      "result": {
        "status": "pass",
        "execution_time": 3.1
      }
    }
  ]
}
```

#### **5. Test Statistics**

**GET `/api/testing/stats/`**
```python
@api_view(['GET'])
def test_statistics(request):
    """Get testing statistics and metrics."""
    from django.db.models import Count, Avg
    from django.utils import timezone
    from datetime import timedelta
    
    # Get date range
    days = int(request.query_params.get('days', 7))
    start_date = timezone.now() - timedelta(days=days)
    
    # Calculate statistics
    total_tests = TestSuite.objects.filter(is_active=True).count()
    recent_results = TestResult.objects.filter(started_at__gte=start_date)
    
    stats = {
        'total_tests': total_tests,
        'recent_tests_run': recent_results.count(),
        'pass_rate': recent_results.filter(status='pass').count() / max(recent_results.count(), 1) * 100,
        'average_execution_time': recent_results.aggregate(Avg('execution_time'))['execution_time__avg'] or 0,
        'tests_by_status': recent_results.values('status').annotate(count=Count('id')),
        'tests_by_category': TestSuite.objects.filter(
            testresult__started_at__gte=start_date
        ).values('category__name').annotate(count=Count('id'))
    }
    
    return Response(stats)
```

**Response:**
```json
{
  "total_tests": 25,
  "recent_tests_run": 150,
  "pass_rate": 94.5,
  "average_execution_time": 4.2,
  "tests_by_status": [
    {"status": "pass", "count": 142},
    {"status": "fail", "count": 5},
    {"status": "error", "count": 3}
  ],
  "tests_by_category": [
    {"category__name": "Authentication", "count": 45},
    {"category__name": "Multi-Tenancy", "count": 38},
    {"category__name": "RBAC System", "count": 32}
  ]
}
```

### Serializers

```python
# backend/testing/serializers.py
from rest_framework import serializers
from .dashboard.models import TestCategory, TestSuite, TestResult

class TestCategorySerializer(serializers.ModelSerializer):
    test_suites_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TestCategory
        fields = '__all__'
    
    def get_test_suites_count(self, obj):
        return obj.testsuite_set.filter(is_active=True).count()

class TestSuiteSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    
    class Meta:
        model = TestSuite
        fields = '__all__'

class TestResultSerializer(serializers.ModelSerializer):
    test_suite_name = serializers.CharField(source='test_suite.name', read_only=True)
    
    class Meta:
        model = TestResult
        fields = '__all__'
```

### URL Configuration

```python
# backend/testing/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import TestCategoryViewSet, TestSuiteViewSet, TestResultViewSet
from . import views

router = DefaultRouter()
router.register(r'categories', TestCategoryViewSet)
router.register(r'suites', TestSuiteViewSet)
router.register(r'results', TestResultViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('run-all/', views.run_all_tests, name='run-all-tests'),
    path('stats/', views.test_statistics, name='test-statistics'),
]
```

### Frontend API Service

```typescript
// frontend/tailadmin-custom/src/services/testingApi.ts
import { apiService } from './api';

export interface TestCategory {
  id: number;
  name: string;
  description: string;
  priority: number;
  is_active: boolean;
  test_suites_count: number;
}

export interface TestSuite {
  id: number;
  category: number;
  name: string;
  description: string;
  test_type: 'unit' | 'integration' | 'e2e' | 'security' | 'performance';
  file_path: string;
  function_name: string;
  is_active: boolean;
  last_run: string | null;
  last_status: 'pass' | 'fail' | 'error' | 'not_run';
  category_name?: string;
}

export interface TestResult {
  id: number;
  test_suite: number;
  started_at: string;
  completed_at: string | null;
  status: 'pass' | 'fail' | 'error' | 'running';
  execution_time: number | null;
  error_message: string;
  stack_trace: string;
  test_suite_name?: string;
}

export interface TestStatistics {
  total_tests: number;
  recent_tests_run: number;
  pass_rate: number;
  average_execution_time: number;
  tests_by_status: Array<{status: string; count: number}>;
  tests_by_category: Array<{category__name: string; count: number}>;
}

class TestingApiService {
  // Test Categories
  async getTestCategories(): Promise<ApiResponse<TestCategory[]>> {
    return apiService.request<TestCategory[]>('/api/testing/categories/');
  }

  async runCategoryTests(categoryId: number): Promise<ApiResponse<any>> {
    return apiService.request<any>(`/api/testing/categories/${categoryId}/run_all_tests/`, {
      method: 'POST'
    });
  }

  // Test Suites
  async getTestSuites(): Promise<ApiResponse<TestSuite[]>> {
    return apiService.request<TestSuite[]>('/api/testing/suites/');
  }

  async runTest(testSuiteId: number): Promise<ApiResponse<any>> {
    return apiService.request<any>(`/api/testing/suites/${testSuiteId}/run_test/`, {
      method: 'POST'
    });
  }

  // Test Results
  async getTestResults(params?: {
    test_suite?: number;
    status?: string;
  }): Promise<ApiResponse<TestResult[]>> {
    const queryParams = new URLSearchParams();
    if (params?.test_suite) queryParams.append('test_suite', params.test_suite.toString());
    if (params?.status) queryParams.append('status', params.status);
    
    const url = `/api/testing/results/${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
    return apiService.request<TestResult[]>(url);
  }

  // Bulk Operations
  async runAllTests(): Promise<ApiResponse<any>> {
    return apiService.request<any>('/api/testing/run-all/', {
      method: 'POST'
    });
  }

  // Statistics
  async getTestStatistics(days: number = 7): Promise<ApiResponse<TestStatistics>> {
    return apiService.request<TestStatistics>(`/api/testing/stats/?days=${days}`);
  }
}

export const testingApiService = new TestingApiService();
```

### Test Dashboard Integration

```typescript
// frontend/tailadmin-custom/src/app/(admin)/superadmin/testing/components/TestDashboard.tsx
'use client';

import React, { useState, useEffect } from 'react';
import { testingApiService, TestCategory, TestSuite, TestResult, TestStatistics } from '@/services/testingApi';

export default function TestDashboard() {
  const [categories, setCategories] = useState<TestCategory[]>([]);
  const [testSuites, setTestSuites] = useState<TestSuite[]>([]);
  const [testResults, setTestResults] = useState<TestResult[]>([]);
  const [statistics, setStatistics] = useState<TestStatistics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const [categoriesRes, suitesRes, resultsRes, statsRes] = await Promise.all([
        testingApiService.getTestCategories(),
        testingApiService.getTestSuites(),
        testingApiService.getTestResults(),
        testingApiService.getTestStatistics()
      ]);

      if (categoriesRes.data) setCategories(categoriesRes.data);
      if (suitesRes.data) setTestSuites(suitesRes.data);
      if (resultsRes.data) setTestResults(resultsRes.data);
      if (statsRes.data) setStatistics(statsRes.data);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const runTest = async (testSuiteId: number) => {
    try {
      const response = await testingApiService.runTest(testSuiteId);
      if (response.data) {
        await fetchDashboardData(); // Refresh data
      }
    } catch (error) {
      console.error('Error running test:', error);
    }
  };

  const runCategoryTests = async (categoryId: number) => {
    try {
      const response = await testingApiService.runCategoryTests(categoryId);
      if (response.data) {
        await fetchDashboardData(); // Refresh data
      }
    } catch (error) {
      console.error('Error running category tests:', error);
    }
  };

  const runAllTests = async () => {
    try {
      const response = await testingApiService.runAllTests();
      if (response.data) {
        await fetchDashboardData(); // Refresh data
      }
    } catch (error) {
      console.error('Error running all tests:', error);
    }
  };

  if (loading) {
    return <div>Loading test dashboard...</div>;
  }

  return (
    <div className="p-6">
      {/* Statistics Overview */}
      {statistics && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <div className="bg-white rounded-lg shadow p-4">
            <h3 className="text-lg font-semibold text-gray-900">Total Tests</h3>
            <p className="text-3xl font-bold text-blue-600">{statistics.total_tests}</p>
          </div>
          <div className="bg-white rounded-lg shadow p-4">
            <h3 className="text-lg font-semibold text-gray-900">Recent Runs</h3>
            <p className="text-3xl font-bold text-green-600">{statistics.recent_tests_run}</p>
          </div>
          <div className="bg-white rounded-lg shadow p-4">
            <h3 className="text-lg font-semibold text-gray-900">Pass Rate</h3>
            <p className="text-3xl font-bold text-purple-600">{statistics.pass_rate.toFixed(1)}%</p>
          </div>
          <div className="bg-white rounded-lg shadow p-4">
            <h3 className="text-lg font-semibold text-gray-900">Avg Time</h3>
            <p className="text-3xl font-bold text-orange-600">{statistics.average_execution_time.toFixed(1)}s</p>
          </div>
        </div>
      )}

      {/* Quick Actions */}
      <div className="mb-6 flex gap-4">
        <button
          onClick={runAllTests}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
        >
          Run All Tests
        </button>
        <button
          onClick={fetchDashboardData}
          className="bg-gray-600 text-white px-4 py-2 rounded-lg hover:bg-gray-700"
        >
          Refresh Results
        </button>
      </div>

      {/* Test Categories */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {categories.map((category) => (
          <div key={category.id} className="bg-white rounded-lg shadow p-6">
            <div className="flex justify-between items-start mb-4">
              <div>
                <h3 className="text-lg font-semibold text-gray-900">{category.name}</h3>
                <p className="text-sm text-gray-600">{category.description}</p>
                <p className="text-xs text-gray-500">{category.test_suites_count} tests</p>
              </div>
              <button
                onClick={() => runCategoryTests(category.id)}
                className="bg-green-600 text-white px-3 py-1 rounded text-sm hover:bg-green-700"
              >
                Run All
              </button>
            </div>

            {/* Test Suites in Category */}
            <div className="space-y-3">
              {testSuites
                .filter(suite => suite.category === category.id)
                .map((suite) => (
                  <div key={suite.id} className="border rounded p-3">
                    <div className="flex justify-between items-center">
                      <div>
                        <h4 className="font-medium text-gray-900">{suite.name}</h4>
                        <p className="text-xs text-gray-500">{suite.test_type}</p>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className={`px-2 py-1 rounded text-xs ${
                          suite.last_status === 'pass' ? 'bg-green-100 text-green-800' :
                          suite.last_status === 'fail' ? 'bg-red-100 text-red-800' :
                          suite.last_status === 'error' ? 'bg-orange-100 text-orange-800' :
                          'bg-gray-100 text-gray-800'
                        }`}>
                          {suite.last_status}
                        </span>
                        <button
                          onClick={() => runTest(suite.id)}
                          className="bg-blue-600 text-white px-2 py-1 rounded text-xs hover:bg-blue-700"
                        >
                          Run
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

### Implementation Steps

#### **1. Backend Setup (Week 1)**
```bash
# Create testing app
python manage.py startapp testing

# Add to INSTALLED_APPS
INSTALLED_APPS = [
    # ... existing apps
    'testing',
]

# Run migrations
python manage.py makemigrations testing
python manage.py migrate
```

#### **2. API Endpoints (Week 2)**
- Implement all API views
- Create serializers
- Set up URL routing
- Test API endpoints

#### **3. Frontend Integration (Week 3)**
- Create testing API service
- Build dashboard components
- Implement real-time updates
- Add error handling

#### **4. Test Suite Development (Week 4-10)**
- Create tests for each feature
- Organize tests by category
- Implement test runners
- Add performance monitoring

This comprehensive testing dashboard system provides complete visibility into system health and allows superadmin to monitor and execute tests for all features in real-time. 