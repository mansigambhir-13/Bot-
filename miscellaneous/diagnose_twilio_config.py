#!/usr/bin/env python3
"""Diagnose Twilio configuration and test basic functionality"""

import os
import asyncio
from dotenv import load_dotenv
import httpx

# Load environment variables
load_dotenv()


def check_env_vars():
    """Check if all required Twilio environment variables are set"""
    print("=== Checking Environment Variables ===")
    
    required_vars = {
        "TWILIO_ACCOUNT_SID": os.getenv("TWILIO_ACCOUNT_SID"),
        "TWILIO_AUTH_TOKEN": os.getenv("TWILIO_AUTH_TOKEN"),
        "TWILIO_WHATSAPP_NUMBER": os.getenv("TWILIO_WHATSAPP_NUMBER"),
    }
    
    optional_vars = {
        "TEST_PHONE_NUMBER": os.getenv("TEST_PHONE_NUMBER"),
        "E2E_BUCKET_NAME": os.getenv("E2E_BUCKET_NAME"),
    }
    
    all_good = True
    
    print("\nRequired Variables:")
    for var, value in required_vars.items():
        if value:
            # Mask sensitive parts
            if "TOKEN" in var or "SID" in var:
                masked_value = value[:6] + "..." + value[-4:] if len(value) > 10 else "***"
            else:
                masked_value = value
            print(f"  ✓ {var}: {masked_value}")
        else:
            print(f"  ✗ {var}: NOT SET")
            all_good = False
    
    print("\nOptional Variables:")
    for var, value in optional_vars.items():
        if value:
            print(f"  ✓ {var}: {value}")
        else:
            print(f"  - {var}: NOT SET")
    
    return all_good


async def test_twilio_api():
    """Test basic Twilio API connectivity"""
    print("\n=== Testing Twilio API Connectivity ===")
    
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    
    if not account_sid or not auth_token:
        print("  ✗ Cannot test API - missing credentials")
        return False
    
    # Test API endpoint (get account info)
    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}.json"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                auth=(account_sid, auth_token),
                timeout=10.0
            )
            
            if response.status_code == 200:
                print(f"  ✓ API Connection successful")
                account_data = response.json()
                print(f"  ✓ Account Status: {account_data.get('status', 'unknown')}")
                print(f"  ✓ Account Type: {account_data.get('type', 'unknown')}")
                return True
            else:
                print(f"  ✗ API Connection failed: Status {response.status_code}")
                print(f"  ✗ Response: {response.text[:200]}")
                return False
                
    except Exception as e:
        print(f"  ✗ API Connection error: {e}")
        return False


async def test_whatsapp_number():
    """Test if WhatsApp number is properly configured"""
    print("\n=== Testing WhatsApp Number Configuration ===")
    
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    
    if not all([account_sid, auth_token, whatsapp_number]):
        print("  ✗ Cannot test - missing configuration")
        return False
    
    # Format check
    if not whatsapp_number.startswith("+"):
        print(f"  ⚠ WhatsApp number should start with '+': {whatsapp_number}")
    else:
        print(f"  ✓ WhatsApp number format looks correct: {whatsapp_number}")
    
    return True


async def test_send_capability():
    """Test if we can prepare a message (without actually sending)"""
    print("\n=== Testing Message Preparation ===")
    
    from_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    test_to_number = os.getenv("TEST_PHONE_NUMBER", "+1234567890")
    
    if not from_number:
        print("  ✗ No WhatsApp number configured")
        return False
    
    # Prepare test message data
    data = {
        "From": f"whatsapp:{from_number}",
        "To": f"whatsapp:{test_to_number}",
        "Body": "Test message (not sent)"
    }
    
    print(f"  ✓ Message data prepared successfully")
    print(f"    From: {data['From']}")
    print(f"    To: {data['To']}")
    print(f"    Body: {data['Body']}")
    
    return True


async def main():
    """Run all diagnostics"""
    print("Twilio WhatsApp Configuration Diagnostics")
    print("=" * 50)
    
    # Check environment variables
    env_ok = check_env_vars()
    
    if not env_ok:
        print("\n⚠ Please set all required environment variables in your .env file")
        return
    
    # Test API connectivity
    api_ok = await test_twilio_api()
    
    # Test WhatsApp number
    number_ok = await test_whatsapp_number()
    
    # Test message preparation
    prep_ok = await test_send_capability()
    
    # Summary
    print("\n" + "=" * 50)
    print("Diagnostic Summary:")
    print(f"  Environment Variables: {'✓ OK' if env_ok else '✗ FAILED'}")
    print(f"  API Connectivity: {'✓ OK' if api_ok else '✗ FAILED'}")
    print(f"  WhatsApp Number: {'✓ OK' if number_ok else '✗ FAILED'}")
    print(f"  Message Preparation: {'✓ OK' if prep_ok else '✗ FAILED'}")
    
    if all([env_ok, api_ok, number_ok, prep_ok]):
        print("\n✓ All diagnostics passed! The parallel sender should work correctly.")
    else:
        print("\n✗ Some diagnostics failed. Please fix the issues above.")


if __name__ == "__main__":
    asyncio.run(main())