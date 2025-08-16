"""
Simple test script to verify API functionality.

Usage:
    python test_api.py
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000/api/v1"

def test_api():
    """Test the API endpoints"""
    
    print("🚀 Testing Shopify Insights Fetcher API")
    print("=" * 50)
    
    # Test health check
    print("1. Testing health check...")
    response = requests.get("http://localhost:8000/health")
    print(f"Health check: {response.status_code} - {response.json()}")
    
    # Test create brand
    print("\n2. Testing brand creation...")
    brand_data = {
        "website_url": "https://memy.co.in"
    }
    
    response = requests.post(f"{BASE_URL}/brands/", json=brand_data)
    print(f"Create brand: {response.status_code}")
    
    if response.status_code == 201:
        brand = response.json()
        brand_id = brand["id"]
        print(f"Created brand with ID: {brand_id}")
        
        # Test get brand
        print("\n3. Testing get brand...")
        response = requests.get(f"{BASE_URL}/brands/{brand_id}")
        print(f"Get brand: {response.status_code}")
        print(f"Brand name: {response.json().get('brand_name', 'N/A')}")
        
        # Test get products
        print("\n4. Testing get products...")
        response = requests.get(f"{BASE_URL}/brands/{brand_id}/products")
        print(f"Get products: {response.status_code}")
        products = response.json()
        print(f"Found {len(products)} products")
        
        # Test get FAQs
        print("\n5. Testing get FAQs...")
        response = requests.get(f"{BASE_URL}/brands/{brand_id}/faqs")
        print(f"Get FAQs: {response.status_code}")
        faqs = response.json()
        print(f"Found {len(faqs)} FAQs")
        
        # Test get all brands
        print("\n6. Testing get all brands...")
        response = requests.get(f"{BASE_URL}/brands/")
        print(f"Get all brands: {response.status_code}")
        brands = response.json()
        print(f"Total brands: {len(brands)}")
        
    else:
        print(f"Failed to create brand: {response.text}")

if __name__ == "__main__":
    test_api()