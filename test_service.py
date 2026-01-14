#!/usr/bin/env python3
"""
Quick test script to verify SmaugNode is working
Run with: uv run python test_service.py
"""

import asyncio
import httpx
import json
import sys
from datetime import datetime

BASE_URL = "http://localhost:8200"

async def test_health():
    """Test health endpoint"""
    print("Testing health endpoint...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/health")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Health check passed: {data['status']}")
                print(f"   Hostname: {data['hostname']}")
                print(f"   Capabilities: {', '.join(data['capabilities'])}")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False

async def test_auth():
    """Test authentication"""
    print("\nTesting authentication...")
    
    # First, create a test token
    from src.smaugnode.utils.auth import create_service_token
    token = create_service_token()
    print(f"✅ Created test token")
    
    # Test authenticated endpoint
    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        try:
            response = await client.get(f"{BASE_URL}/system/info", headers=headers)
            if response.status_code == 200:
                print(f"✅ Authentication successful")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            return False

async def test_gpu_inference():
    """Test GPU inference if available"""
    print("\nTesting GPU inference...")
    
    from src.smaugnode.utils.auth import create_service_token
    token = create_service_token()
    
    task_data = {
        "task_id": f"test-{datetime.now().timestamp()}",
        "task_type": "gpu_inference",
        "description": "Test GPU inference",
        "parameters": {
            "model": "llama3.1:latest",
            "prompt": "Hello! Please respond with a brief greeting.",
            "temperature": 0.7,
            "max_tokens": 50
        }
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        headers = {"Authorization": f"Bearer {token}"}
        try:
            print("   Submitting inference task...")
            response = await client.post(
                f"{BASE_URL}/tasks",
                json=task_data,
                headers=headers
            )
            
            if response.status_code == 200:
                result = response.json()
                if result['status'] == 'completed':
                    print(f"✅ GPU inference successful")
                    print(f"   Response: {result['result']['response'][:100]}...")
                    print(f"   Duration: {result['processing_time']:.2f}s")
                else:
                    print(f"⏳ Task status: {result['status']}")
                return True
            else:
                print(f"❌ GPU inference failed: {response.status_code}")
                print(f"   Error: {response.text}")
                return False
        except Exception as e:
            print(f"❌ GPU inference error: {e}")
            return False

async def main():
    """Run all tests"""
    print("🧪 SmaugNode Test Suite")
    print("=" * 50)
    
    # Check if service is running
    try:
        async with httpx.AsyncClient() as client:
            await client.get(BASE_URL, timeout=2.0)
    except:
        print(f"❌ Service not running at {BASE_URL}")
        print("   Please start the service with: uv run python run.py")
        sys.exit(1)
    
    # Run tests
    results = []
    results.append(await test_health())
    results.append(await test_auth())
    
    # Only test GPU if health check shows it's available
    health_response = await httpx.AsyncClient().get(f"{BASE_URL}/health")
    if health_response.status_code == 200:
        health_data = health_response.json()
        if "gpu_inference" in health_data.get("capabilities", []):
            results.append(await test_gpu_inference())
        else:
            print("\n⚠️  GPU inference not available, skipping GPU test")
    
    # Summary
    print("\n" + "=" * 50)
    passed = sum(results)
    total = len(results)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
