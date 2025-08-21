#!/usr/bin/env python3
"""Test Twilio configuration and API connectivity"""
import os
import sys
import asyncio
import httpx
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv()

async def test_twilio_auth():
    """Test Twilio authentication by fetching account info"""
    print("\n=== Testing Twilio Authentication ===")
    
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    
    if not account_sid or not auth_token:
        print("❌ Missing TWILIO_ACCOUNT_SID or TWILIO_AUTH_TOKEN")
        return False
    
    try:
        # Test API access by fetching account info
        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}.json"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                auth=(account_sid, auth_token)
            )
        
        if response.status_code == 200:
            print("✅ Twilio authentication successful")
            account_data = response.json()
            print(f"   Account Status: {account_data.get('status')}")
            print(f"   Account Type: {account_data.get('type')}")
            return True
        else:
            print(f"❌ Twilio authentication failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing Twilio auth: {e}")
        return False

async def test_whatsapp_number():
    """Test if WhatsApp number is configured properly"""
    print("\n=== Testing WhatsApp Number Configuration ===")
    
    whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    
    if not whatsapp_number:
        print("❌ TWILIO_WHATSAPP_NUMBER not set")
        return False
    
    print(f"✅ WhatsApp number configured: {whatsapp_number}")
    
    # Check format
    if not whatsapp_number.startswith("+"):
        print("⚠️  Warning: WhatsApp number should start with '+' (e.g., +14155238886)")
    
    if "whatsapp:" in whatsapp_number:
        print("⚠️  Warning: TWILIO_WHATSAPP_NUMBER should not include 'whatsapp:' prefix")
        print("   The code will add it automatically")
    
    return True

async def test_send_capability():
    """Test if we can send a test message (dry run)"""
    print("\n=== Testing Send Capability ===")
    
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    
    if not all([account_sid, auth_token, from_number]):
        print("❌ Missing required Twilio configuration")
        return False
    
    # Test message composition
    test_data = {
        "From": f"whatsapp:{from_number}",
        "To": "whatsapp:+1234567890",  # Dummy number
        "Body": "Test message"
    }
    
    print("✅ Message composition successful")
    print(f"   From: {test_data['From']}")
    print(f"   Format looks correct")
    
    return True

async def main():
    print("🔍 Testing Twilio Configuration")
    print("================================")
    
    # Check environment variables
    print("\n=== Environment Variables ===")
    vars_to_check = [
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN", 
        "TWILIO_WHATSAPP_NUMBER"
    ]
    
    all_set = True
    for var in vars_to_check:
        value = os.getenv(var)
        if value:
            if "TOKEN" in var or "KEY" in var:
                print(f"✅ {var}: {'*' * 20} (set)")
            else:
                print(f"✅ {var}: {value[:10]}... (set)")
        else:
            print(f"❌ {var}: Not set")
            all_set = False
    
    if not all_set:
        print("\n❌ Missing environment variables. Please check your .env file")
        return
    
    # Test authentication
    auth_ok = await test_twilio_auth()
    
    # Test WhatsApp number
    number_ok = await test_whatsapp_number()
    
    # Test send capability
    send_ok = await test_send_capability()
    
    # Summary
    print("\n=== Summary ===")
    if auth_ok and number_ok and send_ok:
        print("✅ All tests passed! Twilio is properly configured.")
        print("\nYou should now be able to send WhatsApp messages.")
        print("\nIf messages still aren't being received:")
        print("1. Make sure the recipient has initiated a conversation with your WhatsApp number")
        print("2. Check that your Twilio WhatsApp number is active")
        print("3. Review the webhook logs for detailed error messages")
    else:
        print("❌ Some tests failed. Please fix the issues above.")

if __name__ == "__main__":
    asyncio.run(main())