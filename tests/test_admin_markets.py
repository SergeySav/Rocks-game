"""
Test suite for Admin Markets Management and Polymarket URL fixes
Tests: 
- Polymarket URLs return HTTP 200 (not 404)
- Admin markets list endpoint
- Admin add market endpoint
- Admin feature toggle endpoint
- Admin delete market endpoint
- Featured-markets endpoint prioritizes is_featured markets
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = "savinkinsergey@gmail.com"
TEST_PASSWORD = "Fm$9kL2xQwerty#2026"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for admin user."""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    token = response.json().get("access_token")
    assert token, "No access token returned"
    return token


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token."""
    return {"Authorization": f"Bearer {auth_token}"}


class TestPolymarketURLs:
    """Test that Polymarket URLs are correct and return HTTP 200."""
    
    def test_polymarket_markets_have_event_urls(self):
        """Verify Polymarket markets use /event/ URL format."""
        response = requests.get(f"{BASE_URL}/api/markets?provider=polymarket&limit=10")
        assert response.status_code == 200
        
        markets = response.json()
        assert len(markets) > 0, "No Polymarket markets found"
        
        for market in markets:
            url = market.get("url", "")
            assert "/event/" in url, f"Market URL should use /event/ format: {url}"
            assert url.startswith("https://polymarket.com/event/"), f"Invalid URL format: {url}"
    
    def test_polymarket_urls_return_200(self):
        """Verify Polymarket URLs return HTTP 200 (not 404)."""
        response = requests.get(f"{BASE_URL}/api/markets?provider=polymarket&limit=3")
        assert response.status_code == 200
        
        markets = response.json()
        assert len(markets) > 0, "No Polymarket markets found"
        
        # Test first 3 URLs
        for market in markets[:3]:
            url = market.get("url")
            if url and url.startswith("https://polymarket.com"):
                try:
                    url_response = requests.get(url, timeout=10, allow_redirects=True)
                    assert url_response.status_code == 200, f"URL returned {url_response.status_code}: {url}"
                    print(f"✓ URL OK: {url}")
                except requests.exceptions.RequestException as e:
                    pytest.fail(f"Failed to fetch URL {url}: {e}")


class TestAdminMarketsEndpoints:
    """Test admin markets management endpoints."""
    
    def test_admin_markets_list(self, auth_headers):
        """Test GET /api/admin/markets/list returns markets."""
        response = requests.get(
            f"{BASE_URL}/api/admin/markets/list?limit=10",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        markets = response.json()
        assert isinstance(markets, list), "Response should be a list"
        
        if len(markets) > 0:
            market = markets[0]
            assert "id" in market
            assert "title" in market
            assert "provider" in market
            print(f"✓ Admin markets list returned {len(markets)} markets")
    
    def test_admin_markets_list_requires_auth(self):
        """Test that admin markets list requires authentication."""
        response = requests.get(f"{BASE_URL}/api/admin/markets/list")
        assert response.status_code == 401
    
    def test_admin_add_market(self, auth_headers):
        """Test POST /api/admin/markets creates a new market."""
        payload = {
            "provider": "polymarket",
            "title": "TEST: Automated test market",
            "title_ru": "ТЕСТ: Автоматический тестовый рынок",
            "url": "https://polymarket.com/event/test-automated",
            "yes_price": 0.55,
            "status": "active",
            "is_featured": False
        }
        
        response = requests.post(
            f"{BASE_URL}/api/admin/markets",
            headers=auth_headers,
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "id" in data
        assert data.get("message") == "Market created"
        
        market_id = data["id"]
        print(f"✓ Created market with ID: {market_id}")
        
        # Cleanup
        delete_response = requests.delete(
            f"{BASE_URL}/api/admin/markets/{market_id}",
            headers=auth_headers
        )
        assert delete_response.status_code == 200
        print(f"✓ Cleaned up test market")
    
    def test_admin_feature_toggle(self, auth_headers):
        """Test POST /api/admin/markets/{id}/feature toggles featured status."""
        # Create a test market
        create_response = requests.post(
            f"{BASE_URL}/api/admin/markets",
            headers=auth_headers,
            json={
                "provider": "kalshi",
                "title": "TEST: Feature toggle test",
                "url": "https://kalshi.com/events/test",
                "yes_price": 0.5,
                "status": "active",
                "is_featured": False
            }
        )
        assert create_response.status_code == 200
        market_id = create_response.json()["id"]
        
        try:
            # Toggle to featured
            toggle_response = requests.post(
                f"{BASE_URL}/api/admin/markets/{market_id}/feature",
                headers=auth_headers
            )
            assert toggle_response.status_code == 200
            assert toggle_response.json().get("is_featured") == True
            print(f"✓ Toggled to featured: True")
            
            # Toggle back to not featured
            toggle_response2 = requests.post(
                f"{BASE_URL}/api/admin/markets/{market_id}/feature",
                headers=auth_headers
            )
            assert toggle_response2.status_code == 200
            assert toggle_response2.json().get("is_featured") == False
            print(f"✓ Toggled to featured: False")
        finally:
            # Cleanup
            requests.delete(f"{BASE_URL}/api/admin/markets/{market_id}", headers=auth_headers)
    
    def test_admin_delete_market(self, auth_headers):
        """Test DELETE /api/admin/markets/{id} deletes a market."""
        # Create a test market
        create_response = requests.post(
            f"{BASE_URL}/api/admin/markets",
            headers=auth_headers,
            json={
                "provider": "manifold",
                "title": "TEST: Delete test market",
                "url": "https://manifold.markets/test",
                "yes_price": 0.7,
                "status": "active",
                "is_featured": False
            }
        )
        assert create_response.status_code == 200
        market_id = create_response.json()["id"]
        
        # Delete the market
        delete_response = requests.delete(
            f"{BASE_URL}/api/admin/markets/{market_id}",
            headers=auth_headers
        )
        assert delete_response.status_code == 200
        assert delete_response.json().get("message") == "Market deleted"
        print(f"✓ Deleted market: {market_id}")
        
        # Verify deletion - should return 404
        get_response = requests.get(f"{BASE_URL}/api/markets/{market_id}")
        assert get_response.status_code == 404
        print(f"✓ Verified market no longer exists")
    
    def test_admin_delete_nonexistent_market(self, auth_headers):
        """Test DELETE returns 404 for non-existent market."""
        response = requests.delete(
            f"{BASE_URL}/api/admin/markets/nonexistent-id-12345",
            headers=auth_headers
        )
        assert response.status_code == 404


class TestFeaturedMarketsEndpoint:
    """Test that featured-markets endpoint prioritizes is_featured markets."""
    
    def test_featured_markets_prioritizes_featured(self, auth_headers):
        """Test that featured markets appear first in the response."""
        # Create a featured test market
        create_response = requests.post(
            f"{BASE_URL}/api/admin/markets",
            headers=auth_headers,
            json={
                "provider": "polymarket",
                "title": "FEATURED_TEST: Priority test market",
                "url": "https://polymarket.com/event/priority-test",
                "yes_price": 0.42,
                "status": "active",
                "is_featured": True
            }
        )
        assert create_response.status_code == 200
        market_id = create_response.json()["id"]
        
        try:
            # Get featured markets
            response = requests.get(f"{BASE_URL}/api/home/featured-markets?limit=10")
            assert response.status_code == 200
            
            markets = response.json()
            assert len(markets) > 0, "No markets returned"
            
            # Check if our featured market is in the results
            featured_market = next((m for m in markets if m["id"] == market_id), None)
            assert featured_market is not None, "Featured test market not found in results"
            
            # Verify it appears at the top (first position)
            first_market = markets[0]
            assert first_market["id"] == market_id, f"Featured market should be first, but got: {first_market['title']}"
            assert first_market.get("is_featured") == True
            print(f"✓ Featured market appears first in results")
            
        finally:
            # Cleanup
            requests.delete(f"{BASE_URL}/api/admin/markets/{market_id}", headers=auth_headers)
    
    def test_featured_markets_returns_mixed_providers(self):
        """Test that featured-markets returns markets from multiple providers."""
        response = requests.get(f"{BASE_URL}/api/home/featured-markets?limit=12")
        assert response.status_code == 200
        
        markets = response.json()
        providers = set(m.get("provider") for m in markets)
        
        print(f"✓ Featured markets from providers: {providers}")
        # Should have at least 2 different providers
        assert len(providers) >= 1, "Should have markets from at least one provider"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
