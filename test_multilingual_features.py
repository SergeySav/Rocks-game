#!/usr/bin/env python3

import requests
import sys
import json
import re
from datetime import datetime
from typing import Dict, Any, Optional

class MultilingualTester:
    def __init__(self, base_url="https://forecast-insight-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.admin_token = None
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
        
        if auth_required and self.admin_token:
            headers['Authorization'] = f'Bearer {self.admin_token}'
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method.upper() == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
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

    def login_admin(self):
        """Login with admin credentials"""
        data = {
            "email": "admin@example.com",
            "password": "secret12"
        }
        success, response = self.make_request('POST', '/auth/login', data, 200)
        
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            self.log_test("Admin Login", True)
            return True
        else:
            self.log_test("Admin Login", False, str(response))
            return False

    def has_cyrillic(self, text: str) -> bool:
        """Check if text contains Cyrillic characters"""
        return bool(re.search(r'[\u0400-\u04FF]', text or ''))

    def has_chinese(self, text: str) -> bool:
        """Check if text contains Chinese characters"""
        return bool(re.search(r'[\u4e00-\u9fff]', text or ''))

    def has_french_chars(self, text: str) -> bool:
        """Check if text contains French-specific characters"""
        return bool(re.search(r'[àâäéèêëïîôöùûüÿç]', text or ''))

    def has_spanish_chars(self, text: str) -> bool:
        """Check if text contains Spanish-specific characters"""
        return bool(re.search(r'[áéíóúüñ¿¡]', text or ''))

    def test_news_multilingual_fields(self):
        """Test that news items have proper multilingual fields"""
        success, response = self.make_request('GET', '/news?limit=20')
        
        if not success or not isinstance(response, list):
            self.log_test("Get News List", False, "Failed to get news list")
            return False
        
        self.log_test("Get News List", True, f"Found {len(response)} news items")
        
        if not response:
            self.log_test("News Multilingual Fields", False, "No news items to test")
            return False
        
        # Check multilingual fields structure
        news_item = response[0]
        required_fields = [
            'title_ru', 'title_en', 'title_fr', 'title_es', 'title_zh',
            'body_ru', 'body_en', 'body_fr', 'body_es', 'body_zh'
        ]
        
        has_all_fields = all(field in news_item for field in required_fields)
        self.log_test("News Has All Multilingual Fields", has_all_fields)
        
        # Check for actual multilingual content
        cyrillic_found = False
        chinese_found = False
        french_found = False
        spanish_found = False
        
        for item in response[:10]:  # Check first 10 items
            if self.has_cyrillic(item.get('title_ru', '') + item.get('body_ru', '')):
                cyrillic_found = True
            if self.has_chinese(item.get('title_zh', '') + item.get('body_zh', '')):
                chinese_found = True
            if self.has_french_chars(item.get('title_fr', '') + item.get('body_fr', '')):
                french_found = True
            if self.has_spanish_chars(item.get('title_es', '') + item.get('body_es', '')):
                spanish_found = True
        
        self.log_test("News Contains Cyrillic (RU)", cyrillic_found, 
                     "Found Cyrillic characters in Russian fields" if cyrillic_found else "No Cyrillic found")
        self.log_test("News Contains Chinese (ZH)", chinese_found,
                     "Found Chinese characters in Chinese fields" if chinese_found else "No Chinese found")
        
        # Print sample content for verification
        if response:
            sample = response[0]
            print(f"   Sample RU title: {sample.get('title_ru', '')[:50]}...")
            print(f"   Sample ZH title: {sample.get('title_zh', '')[:50]}...")
            print(f"   Sample FR title: {sample.get('title_fr', '')[:50]}...")
            print(f"   Sample ES title: {sample.get('title_es', '')[:50]}...")
        
        return success

    def test_articles_multilingual_fields(self):
        """Test that articles have proper multilingual fields"""
        success, response = self.make_request('GET', '/articles?limit=20')
        
        if not success or not isinstance(response, list):
            self.log_test("Get Articles List", False, "Failed to get articles list")
            return False
        
        self.log_test("Get Articles List", True, f"Found {len(response)} articles")
        
        if not response:
            self.log_test("Articles Multilingual Fields", False, "No articles to test")
            return False
        
        # Check multilingual fields structure
        article = response[0]
        required_fields = [
            'title_ru', 'title_en', 'title_fr', 'title_es', 'title_zh',
            'body_ru', 'body_en', 'body_fr', 'body_es', 'body_zh'
        ]
        
        has_all_fields = all(field in article for field in required_fields)
        self.log_test("Articles Have All Multilingual Fields", has_all_fields)
        
        # Check for actual multilingual content
        cyrillic_found = False
        chinese_found = False
        
        for item in response:
            if self.has_cyrillic(item.get('title_ru', '') + item.get('body_ru', '')):
                cyrillic_found = True
            if self.has_chinese(item.get('title_zh', '') + item.get('body_zh', '')):
                chinese_found = True
        
        self.log_test("Articles Contain Cyrillic (RU)", cyrillic_found)
        self.log_test("Articles Contain Chinese (ZH)", chinese_found)
        
        # Check if we have at least 4 articles (as mentioned in requirements)
        has_four_articles = len(response) >= 4
        self.log_test("Has At Least 4 Articles", has_four_articles, f"Found {len(response)} articles")
        
        return success

    def test_admin_import_news(self):
        """Test admin news import functionality"""
        if not self.admin_token:
            self.log_test("Admin Import News", False, "No admin token")
            return False
        
        # Get current news count
        success, current_news = self.make_request('GET', '/news')
        if not success:
            self.log_test("Admin Import News", False, "Could not get current news count")
            return False
        
        current_count = len(current_news) if isinstance(current_news, list) else 0
        print(f"   Current news count: {current_count}")
        
        # Import news
        data = {"limit": 3}  # Import fewer to avoid timeout
        success, response = self.make_request('POST', '/admin/news/import', data, 200, auth_required=True)
        
        if success:
            imported = response.get('imported', 0)
            errors = response.get('errors', [])
            self.log_test("Admin Import News", True, f"Imported {imported} news items")
            if errors:
                print(f"   Import errors: {errors}")
        else:
            self.log_test("Admin Import News", False, str(response))
        
        return success

    def test_admin_generate_articles(self):
        """Test admin articles generation functionality"""
        if not self.admin_token:
            self.log_test("Admin Generate Articles", False, "No admin token")
            return False
        
        # Get current articles count
        success, current_articles = self.make_request('GET', '/articles')
        if not success:
            self.log_test("Admin Generate Articles", False, "Could not get current articles count")
            return False
        
        current_count = len(current_articles) if isinstance(current_articles, list) else 0
        print(f"   Current articles count: {current_count}")
        
        # Generate articles
        success, response = self.make_request('POST', '/admin/articles/generate', {}, 200, auth_required=True)
        
        if success:
            created = response.get('created', 0)
            self.log_test("Admin Generate Articles", True, f"Generated {created} articles")
        else:
            self.log_test("Admin Generate Articles", False, str(response))
        
        return success

    def test_specific_multilingual_content(self):
        """Test specific multilingual content requirements"""
        # Test news detail with multilingual content
        success, news_list = self.make_request('GET', '/news?limit=5')
        
        if success and news_list:
            for news_item in news_list:
                news_id = news_item['id']
                success, detail = self.make_request('GET', f'/news/{news_id}')
                
                if success:
                    # Check if different languages have different content
                    ru_title = detail.get('title_ru', '')
                    en_title = detail.get('title_en', '')
                    zh_title = detail.get('title_zh', '')
                    
                    # Check if RU and ZH are different from EN (not just fallbacks)
                    ru_different = ru_title != en_title and self.has_cyrillic(ru_title)
                    zh_different = zh_title != en_title and self.has_chinese(zh_title)
                    
                    if ru_different:
                        self.log_test(f"News {news_id[:8]} Has Proper RU Translation", True)
                        break
                    
                    if zh_different:
                        self.log_test(f"News {news_id[:8]} Has Proper ZH Translation", True)
                        break
        
        return True

    def run_all_tests(self):
        """Run all multilingual tests"""
        print("🌍 Starting Multilingual Features Test")
        print(f"Testing against: {self.api_url}")
        print("=" * 60)
        
        # Login as admin
        if not self.login_admin():
            print("❌ Cannot proceed without admin access")
            return 1
        
        # Test multilingual content
        self.test_news_multilingual_fields()
        self.test_articles_multilingual_fields()
        self.test_specific_multilingual_content()
        
        # Test admin functionality
        print("\n🔧 Testing Admin Import/Generate Functions...")
        self.test_admin_import_news()
        self.test_admin_generate_articles()
        
        # Print summary
        print("=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All multilingual tests passed!")
            return 0
        else:
            print("❌ Some tests failed!")
            failed_tests = [t for t in self.test_results if not t['success']]
            print("\nFailed tests:")
            for test in failed_tests:
                print(f"  - {test['name']}: {test['details']}")
            return 1

def main():
    tester = MultilingualTester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())