#!/usr/bin/env python3
"""
Debug script to test MCP server startup
"""

import os
import sys
import subprocess
import time

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

def test_imports():
    """Test if all required imports work"""
    print("Testing imports...")
    
    try:
        import mcp
        print("✓ mcp")
    except ImportError as e:
        print(f"✗ mcp: {e}")
        
    try:
        import pymongo
        print("✓ pymongo")
    except ImportError as e:
        print(f"✗ pymongo: {e}")
        
    try:
        import redis
        print("✓ redis")
    except ImportError as e:
        print(f"✗ redis: {e}")
        
    try:
        import structlog
        print("✓ structlog")
    except ImportError as e:
        print(f"✗ structlog: {e}")
        
    try:
        import httpx
        print("✓ httpx")
    except ImportError as e:
        print(f"✗ httpx: {e}")
        
    try:
        import fal_client
        print("✓ fal_client")
    except ImportError as e:
        print(f"✗ fal_client: {e}")
        
    try:
        import aioboto3
        print("✓ aioboto3")
    except ImportError as e:
        print(f"✗ aioboto3: {e}")
        
    try:
        from PIL import Image
        print("✓ PIL")
    except ImportError as e:
        print(f"✗ PIL: {e}")
        
    try:
        import boto3
        print("✓ boto3")
    except ImportError as e:
        print(f"✗ boto3: {e}")
    
    print("\nTesting project imports...")
    
    try:
        from src.models.mongodb_wrapper import MongoDB
        print("✓ MongoDB wrapper")
    except ImportError as e:
        print(f"✗ MongoDB wrapper: {e}")
        
    try:
        from src.services.tryon_service import TryOnService
        print("✓ TryOnService")
    except ImportError as e:
        print(f"✗ TryOnService: {e}")
        
    try:
        from src.services.image_service import ImageService
        print("✓ ImageService")
    except ImportError as e:
        print(f"✗ ImageService: {e}")

def run_server_test():
    """Try to run the server and capture output"""
    print("\n" + "="*60)
    print("Testing server startup...")
    print("="*60)
    
    server_path = os.path.join(project_root, "src", "mcp", "clothing_tryon_server.py")
    
    if not os.path.exists(server_path):
        print(f"Error: Server not found at {server_path}")
        return
    
    # Set environment
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUTF8'] = '1'
    
    # Run server with a timeout
    try:
        print(f"Running: {sys.executable} {server_path}")
        process = subprocess.Popen(
            [sys.executable, "-u", server_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env
        )
        
        # Give it 2 seconds to start
        time.sleep(2)
        
        # Check if it's still running
        if process.poll() is None:
            print("✓ Server is running")
            process.terminate()
        else:
            print("✗ Server exited immediately")
            stdout, stderr = process.communicate()
            if stdout:
                print("\nSTDOUT:")
                print(stdout)
            if stderr:
                print("\nSTDERR:")
                print(stderr)
            
    except Exception as e:
        print(f"✗ Error running server: {e}")

def check_log_file():
    """Check the server log file for errors"""
    print("\n" + "="*60)
    print("Checking log file...")
    print("="*60)
    
    log_file = "clothing_tryon_server.log"
    
    if os.path.exists(log_file):
        with open(log_file, 'r') as f:
            lines = f.readlines()
            # Show last 20 lines
            recent_lines = lines[-20:] if len(lines) > 20 else lines
            print(f"Last {len(recent_lines)} lines from {log_file}:")
            for line in recent_lines:
                print(line.rstrip())
    else:
        print(f"Log file {log_file} not found")

if __name__ == "__main__":
    print("MCP Server Debug Tool")
    print("="*60)
    
    test_imports()
    run_server_test()
    check_log_file()
    
    print("\nDebug complete!")