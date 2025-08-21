#!/usr/bin/env python3
"""Test Twilio API directly to verify credentials"""
import os
import sys
import requests
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv()

def test_account_info():
    """Test fetching account info"""
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    
    if not account_sid or not auth_token:
        print("❌ Missing credentials")
        return False
    
    print(f"\nTesting with Account SID: {account_sid}")
    
    # Test account endpoint
    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}.json"
    
    try:
        response = requests.get(url, auth=(account_sid, auth_token))
        
        print(f"\nResponse Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Authentication successful!")
            data = response.json()
            print(f"Account Status: {data.get('status')}")
            print(f"Account Type: {data.get('type')}")
            print(f"Friendly Name: {data.get('friendly_name')}")
            return True
        else:
            print("❌ Authentication failed!")
            print(f"Response: {response.text}")
            
            if response.status_code == 401:
                print("\nPossible issues:")
                print("1. Auth token is incorrect")
                print("2. Account SID doesn't match the auth token")
                print("3. You're using test credentials with production API")
            
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_send_message():
    """Test sending a WhatsApp message"""
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    
    if not all([account_sid, auth_token, from_number]):
        print("❌ Missing required credentials")
        return
    
    # Clean from_number
    if from_number.startswith("whatsapp:"):
        from_number = from_number.replace("whatsapp:", "")
    
    print(f"\nTesting message send:")
    print(f"From: whatsapp:{from_number}")
    print(f"Account: {account_sid}")
    
    # Ask for test number
    test_number = input("\nEnter a test WhatsApp number (with country code, e.g., +918810757656): ")
    
    if not test_number.startswith("+"):
        test_number = f"+{test_number}"
    
    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
    
    data = {
        "From": f"whatsapp:{from_number}",
        "To": f"whatsapp:{test_number}",
        "Body": "Test message from Twilio debug script"
    }
    
    print(f"\nSending to: whatsapp:{test_number}")
    
    try:
        response = requests.post(url, data=data, auth=(account_sid, auth_token))
        
        print(f"\nResponse Status: {response.status_code}")
        
        if response.status_code == 201:
            print("✅ Message sent successfully!")
            msg_data = response.json()
            print(f"Message SID: {msg_data.get('sid')}")
            print(f"Status: {msg_data.get('status')}")
        else:
            print("❌ Failed to send message!")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    print("🔍 Testing Twilio Credentials Directly")
    print("=" * 50)
    
    # First test account access
    print("\n1. Testing Account Access:")
    print("-" * 30)
    
    if test_account_info():
        print("\n2. Would you like to test sending a message? (y/n): ", end="")
        if input().lower() == 'y':
            test_send_message()
    else:
        print("\nPlease fix authentication issues before testing message sending.")
        print("\nTo fix:")
        print("1. Go to https://console.twilio.com")
        print("2. Copy your Account SID and Auth Token")
        print("3. Update your .env file")
        print("4. Make sure there are no extra spaces or quotes")

if __name__ == "__main__":
    main()