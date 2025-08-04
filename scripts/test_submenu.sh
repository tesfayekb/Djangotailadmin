#!/bin/bash

# Submenu Functionality Test Script
# Tests the critical submenu functionality to prevent regressions

echo "🧪 Testing Submenu Functionality..."

# Check if development server is running
if ! curl -s http://localhost:3005 > /dev/null; then
    echo "❌ Development server not running on port 3005"
    echo "Please start the server with: npm run dev"
    exit 1
fi

echo "✅ Development server is running"

# Check for common submenu issues
echo "🔍 Checking for common issues..."

# Check if AppSidebar has proper state declaration
if grep -n "const \[openSubmenu" frontend/tailadmin-custom/src/layout/AppSidebar.tsx | head -1 | grep -q "const AppSidebar"; then
    echo "✅ State declaration order is correct"
else
    echo "❌ State declaration order issue detected"
    echo "   openSubmenu should be declared at the top of the component"
    exit 1
fi

# Check if handleSubmenuToggle function exists
if grep -q "handleSubmenuToggle" frontend/tailadmin-custom/src/layout/AppSidebar.tsx; then
    echo "✅ handleSubmenuToggle function exists"
else
    echo "❌ handleSubmenuToggle function missing"
    exit 1
fi

# Check if submenu rendering logic exists
if grep -q "openSubmenu.*type.*menuType" frontend/tailadmin-custom/src/layout/AppSidebar.tsx; then
    echo "✅ Submenu rendering logic exists"
else
    echo "❌ Submenu rendering logic missing"
    exit 1
fi

# Check for proper conditional rendering
if grep -q "block.*hidden" frontend/tailadmin-custom/src/layout/AppSidebar.tsx; then
    echo "✅ Conditional rendering logic exists"
else
    echo "❌ Conditional rendering logic missing"
    exit 1
fi

echo ""
echo "🎉 Submenu functionality test passed!"
echo ""
echo "📋 Manual Testing Checklist:"
echo "1. Open http://localhost:3005"
echo "2. Click on 'Dashboard' menu item"
echo "3. Verify submenu opens with items: Ecommerce, Analytics, Marketing, CRM, Stocks, SaaS, Logistics"
echo "4. Click on 'Dashboard' again to close submenu"
echo "5. Test other menu items with subitems (AI Assistant, E-commerce)"
echo "6. Verify responsive behavior on mobile"
echo ""
echo "✅ All automated checks passed!"
echo "🔍 Please perform manual testing to verify functionality" 