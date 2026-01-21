#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class SpecificFeaturesTester:
    def __init__(self, base_url="https://forecast-insight-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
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
                    expected_status: int = 200) -> tuple[bool, Dict]:
        """Make HTTP request and return success status and response data"""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        headers = {'Content-Type': 'application/json'}
        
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

    def test_no_placeholder_news(self):
        """Test that no placeholder news remain (source_url empty should be 0)"""
        success, response = self.make_request('GET', '/news?limit=100')
        
        if not success or not isinstance(response, list):
            self.log_test("No Placeholder News", False, "Failed to get news list")
            return False
        
        # Count news with empty source_url
        empty_source_count = 0
        total_news = len(response)
        
        for news in response:
            source_url = news.get('source_url', '').strip()
            if not source_url:
                empty_source_count += 1
                print(f"   Found news with empty source_url: {news.get('title_en', 'No title')[:50]}")
        
        success = empty_source_count == 0
        self.log_test("No Placeholder News", success, 
                     f"Found {empty_source_count} news items with empty source_url out of {total_news} total")
        
        return success

    def test_markets_structure_for_columns(self):
        """Test that markets can be grouped by provider for 3-column display"""
        success, response = self.make_request('GET', '/markets?limit=100')
        
        if not success or not isinstance(response, list):
            self.log_test("Markets Structure for Columns", False, "Failed to get markets list")
            return False
        
        # Group by provider
        providers = {}
        for market in response:
            provider = market.get('provider', 'unknown')
            if provider not in providers:
                providers[provider] = []
            providers[provider].append(market)
        
        # Check if we have the expected providers
        expected_providers = ['polymarket', 'kalshi']
        others_count = 0
        
        polymarket_count = len(providers.get('polymarket', []))
        kalshi_count = len(providers.get('kalshi', []))
        
        # Count "others" (anything that's not polymarket or kalshi)
        for provider, markets in providers.items():
            if provider not in expected_providers:
                others_count += len(markets)
        
        print(f"   Polymarket: {polymarket_count} markets")
        print(f"   Kalshi: {kalshi_count} markets") 
        print(f"   Others: {others_count} markets")
        
        # Success if we have markets and they can be grouped
        has_groupable_data = polymarket_count > 0 or kalshi_count > 0 or others_count > 0
        self.log_test("Markets Structure for Columns", has_groupable_data,
                     f"Can group into 3 columns: Polymarket({polymarket_count}), Kalshi({kalshi_count}), Others({others_count})")
        
        return has_groupable_data

    def test_provider_filtering(self):
        """Test that provider filter buttons work"""
        providers_to_test = ['polymarket', 'kalshi', 'opinion']
        all_filters_work = True
        
        for provider in providers_to_test:
            success, response = self.make_request('GET', f'/markets?provider={provider}')
            
            if success and isinstance(response, list):
                # Check if all returned markets are from the requested provider
                if response:  # Only check if there are results
                    all_correct_provider = all(m.get('provider') == provider for m in response)
                    if not all_correct_provider:
                        all_filters_work = False
                        print(f"   Provider filter {provider} returned mixed providers")
                    else:
                        print(f"   Provider filter {provider}: {len(response)} markets")
                else:
                    print(f"   Provider filter {provider}: 0 markets (OK)")
            else:
                all_filters_work = False
                print(f"   Provider filter {provider} failed")
        
        self.log_test("Provider Filter Buttons Work", all_filters_work)
        return all_filters_work

    def run_specific_tests(self):
        """Run tests for specific features mentioned in review request"""
        print("🎯 Testing Specific Features from Review Request")
        print(f"Testing against: {self.api_url}")
        print("=" * 60)
        
        # Test the specific features mentioned
        print("\n📰 Testing News Placeholder Removal...")
        self.test_no_placeholder_news()
        
        print("\n📊 Testing Markets Page Structure...")
        self.test_markets_structure_for_columns()
        
        print("\n🔍 Testing Provider Filter Functionality...")
        self.test_provider_filtering()
        
        # Print summary
        print("=" * 60)
        print(f"📊 Specific Feature Test Results: {self.tests_passed}/{self.tests_run} passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All specific feature tests passed!")
            return 0
        else:
            print("❌ Some specific feature tests failed!")
            failed_tests = [t for t in self.test_results if not t['success']]
            print("\nFailed tests:")
            for test in failed_tests:
                print(f"  - {test['name']}: {test['details']}")
            return 1

def main():
    tester = SpecificFeaturesTester()
    return tester.run_specific_tests()

if __name__ == "__main__":
    sys.exit(main())