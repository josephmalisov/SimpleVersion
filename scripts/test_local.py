#!/usr/bin/env python3
"""
Local testing script for the migration system.

This script helps test the system locally by simulating the workflow.
"""

import os
import sys
import time
import requests
import subprocess
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


def test_manager_api():
    """Test the migration manager API."""
    print("Testing Migration Manager API...")
    
    base_url = "http://localhost:8001"
    headers = {"Authorization": "Bearer dev-token-123"}
    
    try:
        # Test root endpoint
        response = requests.get(f"{base_url}/")
        if response.status_code == 200:
            print("✓ Manager API is running")
        else:
            print(f"✗ Manager API failed: {response.status_code}")
            return False
        
        # Test creating a release
        release_data = {
            "version": "test-1.0.0",
            "image": "ghcr.io/test/sample-app:test-1.0.0"
        }
        response = requests.post(
            f"{base_url}/releases",
            json=release_data,
            headers=headers
        )
        
        if response.status_code == 200:
            release = response.json()
            print(f"✓ Created release: {release['id']}")
            release_id = release['id']
        else:
            print(f"✗ Failed to create release: {response.status_code}")
            return False
        
        # Test creating a deployment
        deployment_data = {
            "release_id": release_id,
            "env": "test"
        }
        response = requests.post(
            f"{base_url}/deployments",
            json=deployment_data,
            headers=headers
        )
        
        if response.status_code == 200:
            deployment = response.json()
            print(f"✓ Created deployment: {deployment['id']}")
        else:
            print(f"✗ Failed to create deployment: {response.status_code}")
            return False
        
        # Test getting windows info
        response = requests.get(f"{base_url}/windows", headers=headers)
        if response.status_code == 200:
            windows = response.json()
            print("✓ Retrieved deployment windows")
            for env, info in windows.items():
                if info:
                    print(f"  {env}: {info['start_time']}-{info['end_time']} ({'open' if info['is_open'] else 'closed'})")
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to manager API. Is it running?")
        return False
    except Exception as e:
        print(f"✗ Error testing manager API: {e}")
        return False


def test_sample_app():
    """Test the sample application."""
    print("\nTesting Sample App...")
    
    try:
        response = requests.get("http://localhost:8000/")
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Sample app is running")
            print(f"  Service: {data['service']}")
            print(f"  Version: {data['version']}")
            print(f"  Environment: {data['environment']}")
            return True
        else:
            print(f"✗ Sample app failed: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to sample app. Is it running?")
        return False
    except Exception as e:
        print(f"✗ Error testing sample app: {e}")
        return False


def test_docker_compose():
    """Test Docker Compose setup."""
    print("\nTesting Docker Compose...")
    
    try:
        # Check if services are running
        result = subprocess.run(
            ["docker", "compose", "ps"],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print("✓ Docker Compose services:")
            for line in result.stdout.split('\n'):
                if 'manager' in line or 'sample-app' in line:
                    print(f"  {line.strip()}")
            return True
        else:
            print(f"✗ Docker Compose failed: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("✗ Docker Compose command timed out")
        return False
    except Exception as e:
        print(f"✗ Error testing Docker Compose: {e}")
        return False


def main():
    """Main test function."""
    print("Migration System - Local Test")
    print("=" * 40)
    
    # Check if Docker Compose is running
    print("Checking if services are running...")
    if not test_docker_compose():
        print("\nPlease start the services first:")
        print("  docker compose up -d")
        return
    
    # Test manager API
    if not test_manager_api():
        print("\nManager API tests failed. Check the logs:")
        print("  docker compose logs manager")
        return
    
    # Test sample app
    if not test_sample_app():
        print("\nSample app tests failed. Check the logs:")
        print("  docker compose logs sample-app")
        return
    
    print("\n" + "=" * 40)
    print("✓ All tests passed!")
    print("\nNext steps:")
    print("1. Push to main branch to trigger build workflow")
    print("2. Use the 'Promote Release' workflow to deploy")
    print("3. Check deployment status in the manager API")


if __name__ == "__main__":
    main() 