#!/usr/bin/env python3
"""Debug Twilio authentication issue"""
import os
import sys
import base64
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv()

def check_credentials():
    """Check and validate Twilio credentials"""
    print("🔍 Checking Twilio Credentials")
    print("=" * 50)
    
    # Get credentials
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    
    print("\n1. Environment Variables:")
    print("-" * 30)
    
    # Check Account SID
    if account_sid:
        print(f"✅ TWILIO_ACCOUNT_SID: {account_sid[:10]}...{account_sid[-4:]}")
        if len(account_sid) != 34:
            print("   ⚠️  Warning: Account SID should be 34 characters long")
            print(f"   Current length: {len(account_sid)}")
        if not account_sid.startswith("AC"):
            print("   ⚠️  Warning: Account SID should start with 'AC'")
    else:
        print("❌ TWILIO_ACCOUNT_SID: Not set")
    
    # Check Auth Token
    if auth_token:
        print(f"✅ TWILIO_AUTH_TOKEN: {'*' * 20} ({len(auth_token)} chars)")
        if len(auth_token) != 32:
            print("   ⚠️  Warning: Auth token should be 32 characters long")
            print(f"   Current length: {len(auth_token)}")
    else:
        print("❌ TWILIO_AUTH_TOKEN: Not set")
    
    # Check WhatsApp Number
    if whatsapp_number:
        print(f"✅ TWILIO_WHATSAPP_NUMBER: {whatsapp_number}")
        if whatsapp_number.startswith("whatsapp:"):
            print("   ⚠️  Warning: Remove 'whatsapp:' prefix from TWILIO_WHATSAPP_NUMBER")
        if not whatsapp_number.startswith("+"):
            print("   ⚠️  Warning: Number should start with '+' (e.g., +14155238886)")
    else:
        print("❌ TWILIO_WHATSAPP_NUMBER: Not set")
    
    print("\n2. Common Issues to Check:")
    print("-" * 30)
    print("• Make sure you're using the Auth Token, not the API Key")
    print("• Verify credentials are from the correct Twilio project")
    print("• Check if your Twilio account is active (not suspended)")
    print("• Ensure no extra spaces or quotes in the .env file")
    
    print("\n3. Testing Authentication:")
    print("-" * 30)
    
    if account_sid and auth_token:
        # Create Basic Auth header like Twilio expects
        credentials = f"{account_sid}:{auth_token}"
        auth_header = base64.b64encode(credentials.encode()).decode()
        print(f"Basic Auth header would be: Basic {auth_header[:20]}...")
        
        # Test with curl command
        print("\n4. Test with curl:")
        print("-" * 30)
        print("Run this command to test authentication:")
        print(f"\ncurl -X GET \\")
        print(f'  "https://api.twilio.com/2010-04-01/Accounts/{account_sid}.json" \\')
        print(f"  -u {account_sid}:YOUR_AUTH_TOKEN")
        print("\nIf this returns account info, credentials are correct.")
        print("If it returns 401, credentials are incorrect.")
    
    print("\n5. Next Steps:")
    print("-" * 30)
    print("1. Double-check your .env file for typos")
    print("2. Regenerate your Auth Token in Twilio Console if needed")
    print("3. Make sure you're using production credentials, not test credentials")
    print("4. Check that your account has WhatsApp enabled")

if __name__ == "__main__":
    check_credentials()