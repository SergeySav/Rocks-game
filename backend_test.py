#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class ForecastInsightAPITester:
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
                response = requests.get(url, headers=headers, timeout=30)
            elif method.upper() == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method.upper() == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=30)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)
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
                    print(f"   Response: {response.text[:200]}")
            
            return success, response_data
            
        except Exception as e:
            print(f"   Request failed: {str(e)}")
            return False, {"error": str(e)}

    def test_health_check(self):
        """Test health endpoint"""
        success, data = self.make_request('GET', '/health')
        self.log_test("Health Check", success and data.get('ok') == True)
        return success

    def test_root_endpoint(self):
        """Test root API endpoint"""
        success, data = self.make_request('GET', '/')
        self.log_test("Root Endpoint", success and 'message' in data)
        return success

    def test_register_user(self, email: str, password: str, display_name: str):
        """Test user registration"""
        data = {
            "email": email,
            "password": password,
            "display_name": display_name
        }
        success, response = self.make_request('POST', '/auth/register', data, 200)
        
        if success:
            self.user_info = response
            # First user should be admin
            is_admin = response.get('is_admin', False)
            self.log_test(f"Register User ({email})", success and 'id' in response)
            self.log_test("First User is Admin", is_admin, f"is_admin: {is_admin}")
        else:
            self.log_test(f"Register User ({email})", False, str(response))
        
        return success

    def test_login_user(self, email: str, password: str):
        """Test user login"""
        data = {
            "email": email,
            "password": password
        }
        success, response = self.make_request('POST', '/auth/login', data, 200)
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.log_test(f"Login User ({email})", True)
        else:
            self.log_test(f"Login User ({email})", False, str(response))
        
        return success

    def test_get_user_info(self):
        """Test getting current user info"""
        success, response = self.make_request('GET', '/auth/me', auth_required=True)
        
        if success:
            self.user_info = response
            self.log_test("Get User Info", True)
        else:
            self.log_test("Get User Info", False, str(response))
        
        return success

    def test_providers_status(self):
        """Test providers status endpoint"""
        success, response = self.make_request('GET', '/providers/status')
        
        expected_keys = ['polymarket', 'kalshi', 'opinion']
        has_all_keys = all(key in response for key in expected_keys)
        
        self.log_test("Providers Status", success and has_all_keys)
        if success:
            print(f"   Polymarket: {response.get('polymarket')}")
            print(f"   Kalshi: {response.get('kalshi')}")
            print(f"   Opinion: {response.get('opinion')}")
        
        return success

    def test_refresh_markets(self):
        """Test markets refresh (admin only)"""
        if not self.user_info or not self.user_info.get('is_admin'):
            self.log_test("Refresh Markets", False, "User is not admin")
            return False
        
        data = {"provider": None}  # Refresh all providers
        success, response = self.make_request('POST', '/markets/refresh', data, 200, auth_required=True)
        
        if success:
            updated_count = response.get('updated', 0)
            errors = response.get('errors', {})
            self.log_test("Refresh Markets", True)
            print(f"   Updated: {updated_count} markets")
            if errors:
                print(f"   Errors: {errors}")
        else:
            self.log_test("Refresh Markets", False, str(response))
        
        return success

    def test_list_markets(self):
        """Test listing markets"""
        success, response = self.make_request('GET', '/markets')
        
        is_list = isinstance(response, list)
        self.log_test("List Markets", success and is_list)
        
        if success and is_list:
            print(f"   Found {len(response)} markets")
            if response:
                # Test market structure
                market = response[0]
                required_fields = ['id', 'provider', 'title', 'url', 'status', 'fetched_at']
                has_required = all(field in market for field in required_fields)
                self.log_test("Market Structure Valid", has_required)
        
        return success

    def test_market_filtering(self):
        """Test market filtering by provider"""
        success, response = self.make_request('GET', '/markets?provider=polymarket')
        
        is_list = isinstance(response, list)
        self.log_test("Filter Markets by Provider", success and is_list)
        
        if success and is_list and response:
            # Check if all markets are from polymarket
            all_polymarket = all(m.get('provider') == 'polymarket' for m in response)
            self.log_test("Provider Filter Works", all_polymarket)
        
        return success

    def test_market_search(self):
        """Test market search functionality"""
        success, response = self.make_request('GET', '/markets?q=test')
        
        is_list = isinstance(response, list)
        self.log_test("Search Markets", success and is_list)
        
        return success

    def test_get_market_detail(self):
        """Test getting market detail"""
        # First get a market ID
        success, markets = self.make_request('GET', '/markets?limit=1')
        
        if not success or not markets:
            self.log_test("Get Market Detail", False, "No markets available")
            return False
        
        market_id = markets[0]['id']
        success, response = self.make_request('GET', f'/markets/{market_id}')
        
        has_required_fields = success and 'id' in response and 'title' in response
        self.log_test("Get Market Detail", has_required_fields)
        
        return success

    def test_create_news(self):
        """Test creating news (admin only)"""
        if not self.user_info or not self.user_info.get('is_admin'):
            self.log_test("Create News", False, "User is not admin")
            return False
        
        data = {
            "title_ru": "Тестовая новость",
            "title_en": "Test News",
            "summary_ru": "Краткое описание тестовой новости",
            "summary_en": "Brief description of test news",
            "body_ru": "## Тестовая новость\n\nЭто тестовая новость для проверки API.",
            "body_en": "## Test News\n\nThis is a test news for API testing.",
            "source_url": "https://example.com",
            "tags": ["test", "api"]
        }
        
        success, response = self.make_request('POST', '/news', data, 200, auth_required=True)
        
        if success and 'id' in response:
            self.test_news_id = response['id']
            self.log_test("Create News", True)
        else:
            self.log_test("Create News", False, str(response))
        
        return success

    def test_list_news(self):
        """Test listing news"""
        success, response = self.make_request('GET', '/news')
        
        is_list = isinstance(response, list)
        self.log_test("List News", success and is_list)
        
        if success and is_list and response:
            news = response[0]
            required_fields = ['id', 'title_ru', 'title_en', 'body_ru', 'body_en']
            has_required = all(field in news for field in required_fields)
            self.log_test("News Structure Valid", has_required)
        
        return success

    def test_get_news_detail(self):
        """Test getting news detail"""
        # Get news list first
        success, news_list = self.make_request('GET', '/news?limit=1')
        
        if not success or not news_list:
            self.log_test("Get News Detail", False, "No news available")
            return False
        
        news_id = news_list[0]['id']
        success, response = self.make_request('GET', f'/news/{news_id}')
        
        has_required_fields = success and 'id' in response and 'title_ru' in response
        self.log_test("Get News Detail", has_required_fields)
        
        return success

    def test_create_article(self):
        """Test creating article (admin only)"""
        if not self.user_info or not self.user_info.get('is_admin'):
            self.log_test("Create Article", False, "User is not admin")
            return False
        
        data = {
            "title_ru": "Тестовая статья",
            "title_en": "Test Article",
            "excerpt_ru": "Краткое описание тестовой статьи",
            "excerpt_en": "Brief description of test article",
            "body_ru": "## Тестовая аналитическая статья\n\nЭто тестовая статья для проверки API.",
            "body_en": "## Test Analytics Article\n\nThis is a test article for API testing.",
            "tags": ["test", "analytics"]
        }
        
        success, response = self.make_request('POST', '/articles', data, 200, auth_required=True)
        
        if success and 'id' in response:
            self.test_article_id = response['id']
            self.log_test("Create Article", True)
        else:
            self.log_test("Create Article", False, str(response))
        
        return success

    def test_list_articles(self):
        """Test listing articles"""
        success, response = self.make_request('GET', '/articles')
        
        is_list = isinstance(response, list)
        self.log_test("List Articles", success and is_list)
        
        return success

    def test_create_comment(self):
        """Test creating comment"""
        # Get a market to comment on
        success, markets = self.make_request('GET', '/markets?limit=1')
        
        if not success or not markets:
            self.log_test("Create Comment", False, "No markets available for commenting")
            return False
        
        market_id = markets[0]['id']
        data = {
            "entity_type": "market",
            "entity_id": market_id,
            "text": "This is a test comment on the market."
        }
        
        success, response = self.make_request('POST', '/comments', data, 200, auth_required=True)
        
        if success and 'id' in response:
            self.test_comment_id = response['id']
            self.log_test("Create Comment", True)
        else:
            self.log_test("Create Comment", False, str(response))
        
        return success

    def test_list_comments(self):
        """Test listing comments"""
        # Get a market to list comments for
        success, markets = self.make_request('GET', '/markets?limit=1')
        
        if not success or not markets:
            self.log_test("List Comments", False, "No markets available")
            return False
        
        market_id = markets[0]['id']
        success, response = self.make_request('GET', f'/comments?entity_type=market&entity_id={market_id}')
        
        is_list = isinstance(response, list)
        self.log_test("List Comments", success and is_list)
        
        return success

    def test_unauthorized_access(self):
        """Test that admin endpoints require authentication"""
        # Try to refresh markets without token
        old_token = self.token
        self.token = None
        
        success, response = self.make_request('POST', '/markets/refresh', {}, 401)
        self.log_test("Unauthorized Access Blocked", success)
        
        # Restore token
        self.token = old_token
        return success

    def test_admin_functionality_with_existing_admin(self):
        """Test admin functionality by trying common admin credentials"""
        # Try common admin credentials (admin password was set to 'admin')
        admin_credentials = [
            ("admin@example.com", "admin"),
            ("admin@example.com", "password"),
            ("admin@example.com", "admin123"),
            ("admin@example.com", "123456"),
        ]
        
        admin_logged_in = False
        for email, password in admin_credentials:
            success, response = self.make_request('POST', '/auth/login', {
                "email": email,
                "password": password
            }, 200)
            
            if success and 'access_token' in response:
                self.token = response['access_token']
                # Verify admin status
                success, user_info = self.make_request('GET', '/auth/me', auth_required=True)
                if success and user_info.get('is_admin'):
                    self.user_info = user_info
                    admin_logged_in = True
                    self.log_test(f"Admin Login ({email})", True)
                    break
        
        if not admin_logged_in:
            self.log_test("Admin Login", False, "Could not login with common admin credentials")
            return False
        
        # Test admin functions
        self.test_refresh_markets()
        self.test_create_news()
        self.test_create_article()
        
        return True

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Forecast Insight Backend API Tests")
        print(f"Testing against: {self.api_url}")
        print("=" * 60)
        
        # Generate unique test user
        timestamp = datetime.now().strftime("%H%M%S")
        test_email = f"test_user_{timestamp}@example.com"
        test_password = "TestPass123!"
        test_name = f"Test User {timestamp}"
        
        # Basic connectivity tests
        self.test_health_check()
        self.test_root_endpoint()
        
        # Authentication flow (regular user)
        self.test_register_user(test_email, test_password, test_name)
        self.test_login_user(test_email, test_password)
        self.test_get_user_info()
        
        # Providers and markets
        self.test_providers_status()
        self.test_list_markets()
        self.test_market_filtering()
        self.test_market_search()
        self.test_get_market_detail()
        
        # Content listing (no admin required)
        self.test_list_news()
        self.test_get_news_detail()
        self.test_list_articles()
        
        # Comments (regular user)
        self.test_create_comment()
        self.test_list_comments()
        
        # Security
        self.test_unauthorized_access()
        
        # Try admin functionality with existing admin
        print("\n🔐 Testing Admin Functionality...")
        self.test_admin_functionality_with_existing_admin()
        
        # Print summary
        print("=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print("❌ Some tests failed!")
            failed_tests = [t for t in self.test_results if not t['success']]
            print("\nFailed tests:")
            for test in failed_tests:
                print(f"  - {test['name']}: {test['details']}")
            return 1

def main():
    tester = ForecastInsightAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())