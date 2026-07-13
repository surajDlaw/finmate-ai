#!/usr/bin/env python3
"""
FinMate AI Backend Testing Suite
Tests all backend endpoints including authentication, CRUD operations, AI categorization, and statistics
"""

import requests
import json
import uuid
from datetime import datetime
import time

# Get backend URL from frontend env
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    return line.split('=')[1].strip()
    except:
        pass
    return "https://money-master-169.preview.emergentagent.com"

BASE_URL = get_backend_url()
API_URL = f"{BASE_URL}/api"

class FinMateBackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.auth_token = None
        self.user_id = None
        self.test_expenses = []
        self.results = {
            "auth": {"passed": 0, "failed": 0, "details": []},
            "expenses": {"passed": 0, "failed": 0, "details": []},
            "ai_categorization": {"passed": 0, "failed": 0, "details": []},
            "statistics": {"passed": 0, "failed": 0, "details": []}
        }
        
    def log_result(self, category, test_name, success, message, response_data=None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        detail = {
            "test": test_name,
            "status": status,
            "message": message,
            "response": response_data
        }
        
        self.results[category]["details"].append(detail)
        if success:
            self.results[category]["passed"] += 1
        else:
            self.results[category]["failed"] += 1
            
        print(f"{status}: {test_name} - {message}")
        
    def test_health_check(self):
        """Test API health check"""
        try:
            response = self.session.get(f"{API_URL}/")
            if response.status_code == 200:
                data = response.json()
                if "FinMate AI API" in data.get("message", ""):
                    print("✅ API Health Check: Backend is running")
                    return True
            print(f"❌ API Health Check Failed: {response.status_code}")
            return False
        except Exception as e:
            print(f"❌ API Health Check Failed: {str(e)}")
            return False
    
    def test_user_registration(self):
        """Test user registration endpoint"""
        # Generate unique test user
        unique_id = str(uuid.uuid4())[:8]
        test_user = {
            "email": f"testuser_{unique_id}@finmate.com",
            "password": "SecurePass123!",
            "name": f"Test User {unique_id}"
        }
        
        try:
            response = self.session.post(f"{API_URL}/auth/register", json=test_user)
            
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.auth_token = data["access_token"]
                    self.user_id = data["user"]["id"]
                    self.session.headers.update({"Authorization": f"Bearer {self.auth_token}"})
                    
                    self.log_result("auth", "User Registration", True, 
                                  f"Successfully registered user: {test_user['email']}", data)
                    return True
                else:
                    self.log_result("auth", "User Registration", False, 
                                  "Missing access_token or user in response", data)
            else:
                self.log_result("auth", "User Registration", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("auth", "User Registration", False, f"Exception: {str(e)}")
            
        return False
    
    def test_user_login(self):
        """Test user login with existing credentials"""
        if not self.auth_token:
            self.log_result("auth", "User Login", False, "No registered user to test login")
            return False
            
        # Extract email from registration
        user_email = None
        for detail in self.results["auth"]["details"]:
            if detail["test"] == "User Registration" and detail["response"]:
                user_email = detail["response"]["user"]["email"]
                break
                
        if not user_email:
            self.log_result("auth", "User Login", False, "Could not find registered user email")
            return False
            
        login_data = {
            "email": user_email,
            "password": "SecurePass123!"
        }
        
        try:
            # Clear auth header for login test
            temp_headers = self.session.headers.copy()
            if "Authorization" in self.session.headers:
                del self.session.headers["Authorization"]
                
            response = self.session.post(f"{API_URL}/auth/login", json=login_data)
            
            # Restore headers
            self.session.headers = temp_headers
            
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.log_result("auth", "User Login", True, 
                                  f"Successfully logged in user: {user_email}", data)
                    return True
                else:
                    self.log_result("auth", "User Login", False, 
                                  "Missing access_token or user in response", data)
            else:
                self.log_result("auth", "User Login", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("auth", "User Login", False, f"Exception: {str(e)}")
            
        return False
    
    def test_get_current_user(self):
        """Test get current user endpoint"""
        if not self.auth_token:
            self.log_result("auth", "Get Current User", False, "No auth token available")
            return False
            
        try:
            response = self.session.get(f"{API_URL}/auth/me")
            
            if response.status_code == 200:
                data = response.json()
                if "id" in data and "email" in data and "name" in data:
                    self.log_result("auth", "Get Current User", True, 
                                  f"Successfully retrieved user info: {data['email']}", data)
                    return True
                else:
                    self.log_result("auth", "Get Current User", False, 
                                  "Missing required fields in user response", data)
            else:
                self.log_result("auth", "Get Current User", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("auth", "Get Current User", False, f"Exception: {str(e)}")
            
        return False
    
    def test_create_expense_with_category(self):
        """Test creating expense with manual category"""
        if not self.auth_token:
            self.log_result("expenses", "Create Expense (Manual Category)", False, "No auth token")
            return False
            
        expense_data = {
            "amount": 250.75,
            "description": "Grocery shopping at supermarket",
            "category": "Food"
        }
        
        try:
            response = self.session.post(f"{API_URL}/expenses", json=expense_data)
            
            if response.status_code == 200:
                data = response.json()
                if all(key in data for key in ["id", "amount", "description", "category"]):
                    if data["category"] == "Food" and data["amount"] == 250.75:
                        self.test_expenses.append(data["id"])
                        self.log_result("expenses", "Create Expense (Manual Category)", True, 
                                      f"Created expense with manual category: {data['category']}", data)
                        return True
                    else:
                        self.log_result("expenses", "Create Expense (Manual Category)", False, 
                                      "Expense data doesn't match input", data)
                else:
                    self.log_result("expenses", "Create Expense (Manual Category)", False, 
                                  "Missing required fields in response", data)
            else:
                self.log_result("expenses", "Create Expense (Manual Category)", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("expenses", "Create Expense (Manual Category)", False, f"Exception: {str(e)}")
            
        return False
    
    def test_create_expense_ai_categorization(self):
        """Test creating expense without category (AI categorization)"""
        if not self.auth_token:
            self.log_result("ai_categorization", "AI Expense Categorization", False, "No auth token")
            return False
            
        expense_data = {
            "amount": 45.50,
            "description": "Uber ride to downtown office"
        }
        
        try:
            response = self.session.post(f"{API_URL}/expenses", json=expense_data)
            
            if response.status_code == 200:
                data = response.json()
                valid_categories = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Education", "Others"]
                
                if all(key in data for key in ["id", "amount", "description", "category"]):
                    if data["category"] in valid_categories:
                        self.test_expenses.append(data["id"])
                        self.log_result("ai_categorization", "AI Expense Categorization", True, 
                                      f"AI categorized expense as: {data['category']}", data)
                        return True
                    else:
                        self.log_result("ai_categorization", "AI Expense Categorization", False, 
                                      f"Invalid category returned: {data['category']}", data)
                else:
                    self.log_result("ai_categorization", "AI Expense Categorization", False, 
                                  "Missing required fields in response", data)
            else:
                self.log_result("ai_categorization", "AI Expense Categorization", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("ai_categorization", "AI Expense Categorization", False, f"Exception: {str(e)}")
            
        return False
    
    def test_get_all_expenses(self):
        """Test getting all user expenses"""
        if not self.auth_token:
            self.log_result("expenses", "Get All Expenses", False, "No auth token")
            return False
            
        try:
            response = self.session.get(f"{API_URL}/expenses")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    if len(data) >= len(self.test_expenses):
                        self.log_result("expenses", "Get All Expenses", True, 
                                      f"Retrieved {len(data)} expenses", data)
                        return True
                    else:
                        self.log_result("expenses", "Get All Expenses", False, 
                                      f"Expected at least {len(self.test_expenses)} expenses, got {len(data)}")
                else:
                    self.log_result("expenses", "Get All Expenses", False, 
                                  "Response is not a list", data)
            else:
                self.log_result("expenses", "Get All Expenses", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("expenses", "Get All Expenses", False, f"Exception: {str(e)}")
            
        return False
    
    def test_get_single_expense(self):
        """Test getting a single expense by ID"""
        if not self.auth_token or not self.test_expenses:
            self.log_result("expenses", "Get Single Expense", False, "No auth token or test expenses")
            return False
            
        expense_id = self.test_expenses[0]
        
        try:
            response = self.session.get(f"{API_URL}/expenses/{expense_id}")
            
            if response.status_code == 200:
                data = response.json()
                if data["id"] == expense_id:
                    self.log_result("expenses", "Get Single Expense", True, 
                                  f"Retrieved expense: {expense_id}", data)
                    return True
                else:
                    self.log_result("expenses", "Get Single Expense", False, 
                                  "Expense ID mismatch", data)
            else:
                self.log_result("expenses", "Get Single Expense", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("expenses", "Get Single Expense", False, f"Exception: {str(e)}")
            
        return False
    
    def test_update_expense(self):
        """Test updating an expense"""
        if not self.auth_token or not self.test_expenses:
            self.log_result("expenses", "Update Expense", False, "No auth token or test expenses")
            return False
            
        expense_id = self.test_expenses[0]
        update_data = {
            "amount": 300.00,
            "description": "Updated grocery shopping expense"
        }
        
        try:
            response = self.session.put(f"{API_URL}/expenses/{expense_id}", json=update_data)
            
            if response.status_code == 200:
                data = response.json()
                if data["amount"] == 300.00 and "Updated grocery" in data["description"]:
                    self.log_result("expenses", "Update Expense", True, 
                                  f"Successfully updated expense: {expense_id}", data)
                    return True
                else:
                    self.log_result("expenses", "Update Expense", False, 
                                  "Updated data doesn't match", data)
            else:
                self.log_result("expenses", "Update Expense", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("expenses", "Update Expense", False, f"Exception: {str(e)}")
            
        return False
    
    def test_monthly_statistics(self):
        """Test monthly statistics endpoint"""
        if not self.auth_token:
            self.log_result("statistics", "Monthly Statistics", False, "No auth token")
            return False
            
        try:
            response = self.session.get(f"{API_URL}/expenses/stats/monthly")
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["total", "count", "categories", "month"]
                
                if all(field in data for field in required_fields):
                    if isinstance(data["categories"], dict) and isinstance(data["total"], (int, float)):
                        self.log_result("statistics", "Monthly Statistics", True, 
                                      f"Retrieved stats - Total: ₹{data['total']}, Count: {data['count']}", data)
                        return True
                    else:
                        self.log_result("statistics", "Monthly Statistics", False, 
                                      "Invalid data types in response", data)
                else:
                    self.log_result("statistics", "Monthly Statistics", False, 
                                  "Missing required fields in response", data)
            else:
                self.log_result("statistics", "Monthly Statistics", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("statistics", "Monthly Statistics", False, f"Exception: {str(e)}")
            
        return False
    
    def test_delete_expense(self):
        """Test deleting an expense"""
        if not self.auth_token or not self.test_expenses:
            self.log_result("expenses", "Delete Expense", False, "No auth token or test expenses")
            return False
            
        expense_id = self.test_expenses[-1]  # Delete the last created expense
        
        try:
            response = self.session.delete(f"{API_URL}/expenses/{expense_id}")
            
            if response.status_code == 200:
                data = response.json()
                if "deleted successfully" in data.get("message", "").lower():
                    self.test_expenses.remove(expense_id)
                    self.log_result("expenses", "Delete Expense", True, 
                                  f"Successfully deleted expense: {expense_id}", data)
                    return True
                else:
                    self.log_result("expenses", "Delete Expense", False, 
                                  "Unexpected response message", data)
            else:
                self.log_result("expenses", "Delete Expense", False, 
                              f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_result("expenses", "Delete Expense", False, f"Exception: {str(e)}")
            
        return False
    
    def test_unauthorized_access(self):
        """Test endpoints without authentication"""
        # Remove auth header temporarily
        temp_headers = self.session.headers.copy()
        if "Authorization" in self.session.headers:
            del self.session.headers["Authorization"]
        
        try:
            response = self.session.get(f"{API_URL}/expenses")
            
            if response.status_code == 401:
                self.log_result("auth", "Unauthorized Access Protection", True, 
                              "Properly rejected unauthorized request")
                success = True
            else:
                self.log_result("auth", "Unauthorized Access Protection", False, 
                              f"Expected 401, got {response.status_code}")
                success = False
                
        except Exception as e:
            self.log_result("auth", "Unauthorized Access Protection", False, f"Exception: {str(e)}")
            success = False
        finally:
            # Restore headers
            self.session.headers = temp_headers
            
        return success
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("=" * 60)
        print("🚀 Starting FinMate AI Backend Testing Suite")
        print("=" * 60)
        print(f"Testing Backend URL: {API_URL}")
        print()
        
        # Health check first
        if not self.test_health_check():
            print("❌ Backend is not accessible. Stopping tests.")
            return False
        
        print("\n📋 Running Authentication Tests...")
        self.test_user_registration()
        self.test_user_login()
        self.test_get_current_user()
        self.test_unauthorized_access()
        
        print("\n📋 Running Expense CRUD Tests...")
        self.test_create_expense_with_category()
        self.test_get_all_expenses()
        self.test_get_single_expense()
        self.test_update_expense()
        
        print("\n📋 Running AI Categorization Tests...")
        self.test_create_expense_ai_categorization()
        
        print("\n📋 Running Statistics Tests...")
        self.test_monthly_statistics()
        
        print("\n📋 Running Cleanup Tests...")
        self.test_delete_expense()
        
        # Print summary
        self.print_summary()
        
        return self.get_overall_success()
    
    def print_summary(self):
        """Print test results summary"""
        print("\n" + "=" * 60)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 60)
        
        total_passed = 0
        total_failed = 0
        
        for category, results in self.results.items():
            passed = results["passed"]
            failed = results["failed"]
            total_passed += passed
            total_failed += failed
            
            status_icon = "✅" if failed == 0 else "❌"
            print(f"{status_icon} {category.upper()}: {passed} passed, {failed} failed")
            
            # Show failed tests
            if failed > 0:
                for detail in results["details"]:
                    if "❌ FAIL" in detail["status"]:
                        print(f"   - {detail['test']}: {detail['message']}")
        
        print("-" * 60)
        overall_status = "✅ ALL TESTS PASSED" if total_failed == 0 else f"❌ {total_failed} TESTS FAILED"
        print(f"OVERALL: {total_passed} passed, {total_failed} failed - {overall_status}")
        print("=" * 60)
    
    def get_overall_success(self):
        """Check if all tests passed"""
        total_failed = sum(results["failed"] for results in self.results.values())
        return total_failed == 0

def main():
    """Main test execution"""
    tester = FinMateBackendTester()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 All backend tests completed successfully!")
        exit(0)
    else:
        print("\n⚠️  Some backend tests failed. Check the details above.")
        exit(1)

if __name__ == "__main__":
    main()