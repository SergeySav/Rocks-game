#!/usr/bin/env python3

import requests
import sys
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional

class AdminImportTester:
    def __init__(self, base_url="https://forecast-insight-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_info = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
        
        self.test_results.append({
            "name": name,
            "success": success,
            "details": details
        })

    def make_request(self, method: str, endpoint: str, data: Optional[Dict] = None, 
                    expected_status: int = 200, auth_required: bool = False) -> tuple[bool, Dict]:
        """Make HTTP request and return success status and response data"""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        headers = {'Content-Type': 'application/json'}
        
        if auth_required and self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers, timeout=60)
            elif method.upper() == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=60)
            elif method.upper() == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=60)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=60)
            else:
                return False, {"error": f"Unsupported method: {method}"}

            success = response.status_code == expected_status
            try:
                response_data = response.json()
            except:
                response_data = {"status_code": response.status_code, "text": response.text[:200]}
            
            if not success:
                print(f"   Expected {expected_status}, got {response.status_code}")
                if response.text:
                    print(f"   Response: {response.text[:500]}")
            
            return success, response_data
            
        except Exception as e:
            print(f"   Request failed: {str(e)}")
            return False, {"error": str(e)}

    def setup_admin_user(self):
        """Setup admin user for testing"""
        # Generate unique test user
        timestamp = datetime.now().strftime("%H%M%S")
        test_email = f"admin_test_{timestamp}@example.com"
        test_password = "AdminPass123!"
        test_name = f"Admin Test {timestamp}"
        
        # Register user
        data = {
            "email": test_email,
            "password": test_password,
            "display_name": test_name
        }
        success, response = self.make_request('POST', '/auth/register', data, 200)
        
        if success:
            is_admin = response.get('is_admin', False)
            self.log_test(f"Register Admin User ({test_email})", success and 'id' in response)
            if not is_admin:
                print(f"   Warning: User is not admin (is_admin: {is_admin})")
        else:
            self.log_test(f"Register Admin User ({test_email})", False, str(response))
            return False
        
        # Login
        login_data = {
            "email": test_email,
            "password": test_password
        }
        success, response = self.make_request('POST', '/auth/login', login_data, 200)
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.log_test(f"Login Admin User ({test_email})", True)
        else:
            self.log_test(f"Login Admin User ({test_email})", False, str(response))
            return False
        
        # Get user info
        success, response = self.make_request('GET', '/auth/me', auth_required=True)
        
        if success:
            self.user_info = response
            is_admin = response.get('is_admin', False)
            self.log_test("Verify Admin Status", is_admin, f"is_admin: {is_admin}")
            return is_admin
        else:
            self.log_test("Get Admin User Info", False, str(response))
            return False

    def test_news_import(self):
        """Test /api/admin/news/import endpoint"""
        if not self.user_info or not self.user_info.get('is_admin'):
            self.log_test("News Import", False, "User is not admin")
            return False
        
        print("   Testing news import (this may take 30-60 seconds due to LLM processing)...")
        
        # Get current news count
        success, current_news = self.make_request('GET', '/news')
        initial_count = len(current_news) if success and isinstance(current_news, list) else 0
        print(f"   Initial news count: {initial_count}")
        
        # Import news
        data = {"limit": 10}
        success, response = self.make_request('POST', '/admin/news/import', data, 200, auth_required=True)
        
        if success:
            imported_count = response.get('imported', 0)
            errors = response.get('errors', [])
            self.log_test("News Import API Call", True)
            print(f"   Imported: {imported_count} news items")
            if errors:
                print(f"   Errors: {len(errors)} errors occurred")
                for error in errors[:3]:  # Show first 3 errors
                    print(f"     - {error}")
            
            # Verify news were actually created
            if imported_count > 0:
                success, new_news = self.make_request('GET', '/news')
                if success and isinstance(new_news, list):
                    new_count = len(new_news)
                    count_increased = new_count > initial_count
                    self.log_test("News Count Increased", count_increased, 
                                f"Before: {initial_count}, After: {new_count}")
                    
                    # Check multilingual fields and source URLs
                    if new_news:
                        recent_news = new_news[0]  # Most recent news
                        has_multilingual = all(field in recent_news for field in 
                                             ['title_ru', 'title_en', 'title_fr', 'title_es', 'title_zh'])
                        has_source_url = bool(recent_news.get('source_url', '').strip())
                        
                        self.log_test("News Has Multilingual Fields", has_multilingual)
                        self.log_test("News Has Source URL", has_source_url, 
                                    f"source_url: {recent_news.get('source_url', 'empty')[:100]}")
                        
                        return True
            else:
                self.log_test("News Import Result", False, "No news items were imported")
        else:
            self.log_test("News Import", False, str(response))
        
        return success

    def test_articles_generate(self):
        """Test /api/admin/articles/generate endpoint"""
        if not self.user_info or not self.user_info.get('is_admin'):
            self.log_test("Articles Generate", False, "User is not admin")
            return False
        
        print("   Testing articles generation (this may take 30-60 seconds due to LLM processing)...")
        
        # Get current articles count
        success, current_articles = self.make_request('GET', '/articles')
        initial_count = len(current_articles) if success and isinstance(current_articles, list) else 0
        print(f"   Initial articles count: {initial_count}")
        
        # Generate articles
        success, response = self.make_request('POST', '/admin/articles/generate', {}, 200, auth_required=True)
        
        if success:
            created_count = response.get('created', 0)
            self.log_test("Articles Generate API Call", True)
            print(f"   Created: {created_count} articles")
            
            # Verify articles were actually created
            if created_count > 0:
                success, new_articles = self.make_request('GET', '/articles')
                if success and isinstance(new_articles, list):
                    new_count = len(new_articles)
                    count_increased = new_count > initial_count
                    expected_count = created_count == 4
                    
                    self.log_test("Articles Count Increased", count_increased, 
                                f"Before: {initial_count}, After: {new_count}")
                    self.log_test("Created 4 Articles", expected_count, 
                                f"Expected: 4, Created: {created_count}")
                    
                    # Check multilingual fields
                    if new_articles:
                        recent_article = new_articles[0]  # Most recent article
                        has_multilingual = all(field in recent_article for field in 
                                             ['title_ru', 'title_en', 'title_fr', 'title_es', 'title_zh',
                                              'excerpt_ru', 'excerpt_en', 'body_ru', 'body_en'])
                        
                        self.log_test("Articles Have Multilingual Fields", has_multilingual)
                        
                        return True
            else:
                self.log_test("Articles Generate Result", False, "No articles were created")
        else:
            self.log_test("Articles Generate", False, str(response))
        
        return success

    def run_admin_tests(self):
        """Run admin import/generate tests"""
        print("🚀 Starting Admin Import/Generate Tests")
        print(f"Testing against: {self.api_url}")
        print("=" * 60)
        
        # Setup admin user
        if not self.setup_admin_user():
            print("❌ Could not setup admin user, skipping admin tests")
            return 1
        
        # Test admin functionality
        self.test_news_import()
        self.test_articles_generate()
        
        # Print summary
        print("=" * 60)
        print(f"📊 Admin Test Results: {self.tests_passed}/{self.tests_run} passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All admin tests passed!")
            return 0
        else:
            print("❌ Some admin tests failed!")
            failed_tests = [t for t in self.test_results if not t['success']]
            print("\nFailed tests:")
            for test in failed_tests:
                print(f"  - {test['name']}: {test['details']}")
            return 1

def main():
    tester = AdminImportTester()
    return tester.run_admin_tests()

if __name__ == "__main__":
    sys.exit(main())