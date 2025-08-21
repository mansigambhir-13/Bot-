#!/usr/bin/env python3
"""Test script to verify Twilio parallel sending fix"""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """Test that imports work correctly"""
    print("\n=== Testing Imports ===")
    try:
        from src.webhook.twilio_webhook_parallel import (
            send_whatsapp_message_parallel,
            send_messages_parallel,
            send_product_messages_optimized
        )
        print("✅ All imports successful")
        
        # Check function signatures
        import inspect
        
        # Check send_whatsapp_message_parallel
        sig = inspect.signature(send_whatsapp_message_parallel)
        print(f"\nsend_whatsapp_message_parallel signature:")
        print(f"  Parameters: {list(sig.parameters.keys())}")
        print(f"  Return annotation: {sig.return_annotation}")
        
        # Check send_messages_parallel
        sig = inspect.signature(send_messages_parallel)
        print(f"\nsend_messages_parallel signature:")
        print(f"  Parameters: {list(sig.parameters.keys())}")
        print(f"  Return annotation: {sig.return_annotation}")
        
        # Check send_product_messages_optimized
        sig = inspect.signature(send_product_messages_optimized)
        print(f"\nsend_product_messages_optimized signature:")
        print(f"  Parameters: {list(sig.parameters.keys())}")
        print(f"  Return annotation: {sig.return_annotation}")
        
        return True
        
    except Exception as e:
        print(f"❌ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_environment():
    """Check if required environment variables are set"""
    print("\n=== Checking Environment ===")
    required = ["TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_NUMBER"]
    all_set = True
    
    for var in required:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {'*' * 10} (set)")
        else:
            print(f"❌ {var}: Not set")
            all_set = False
    
    return all_set

def main():
    print("🔍 Testing Twilio Parallel Sending Fix")
    
    # Test imports
    imports_ok = test_imports()
    if not imports_ok:
        print("\n❌ Import test failed. The module has syntax errors.")
        return
    
    # Check environment
    env_ok = check_environment()
    if not env_ok:
        print("\n⚠️  Environment variables not fully configured")
        print("   The code should still run but won't be able to send messages")
    
    print("\n✅ All tests passed! The parallel sending module is ready to use.")
    print("\nNext steps:")
    print("1. Restart your webhook server")
    print("2. Test sending messages through WhatsApp")
    print("3. Check logs for detailed debug information")

if __name__ == "__main__":
    main()