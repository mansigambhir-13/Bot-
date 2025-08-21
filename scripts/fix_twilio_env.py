#!/usr/bin/env python3
"""Help fix Twilio credentials in .env file"""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def fix_env_file():
    """Guide user to fix .env file"""
    print("🔧 Fixing Twilio Credentials in .env")
    print("=" * 50)
    
    print("\n📋 Please follow these steps:\n")
    
    print("1. Go to Twilio Console:")
    print("   https://console.twilio.com\n")
    
    print("2. Find your credentials:")
    print("   - Account SID: Should start with 'AC' and be 34 characters")
    print("   - Auth Token: Should be 32 characters (click 'View' to see it)")
    print("   - WhatsApp Number: From your WhatsApp Sender (e.g., +14155238886)\n")
    
    print("3. Copy and paste them here:\n")
    
    # Get credentials from user
    account_sid = input("Enter your Account SID: ").strip()
    auth_token = input("Enter your Auth Token: ").strip()
    whatsapp_number = input("Enter your WhatsApp Number (e.g., +14155238886): ").strip()
    
    # Validate
    print("\n🔍 Validating...")
    
    issues = []
    
    # Validate Account SID
    if not account_sid.startswith("AC"):
        issues.append("Account SID should start with 'AC'")
    if len(account_sid) != 34:
        issues.append(f"Account SID should be 34 chars (yours is {len(account_sid)})")
    
    # Validate Auth Token
    if len(auth_token) != 32:
        issues.append(f"Auth Token should be 32 chars (yours is {len(auth_token)})")
    
    # Validate WhatsApp Number
    if whatsapp_number.startswith("whatsapp:"):
        whatsapp_number = whatsapp_number.replace("whatsapp:", "")
        print("   ℹ️  Removed 'whatsapp:' prefix")
    if not whatsapp_number.startswith("+"):
        issues.append("WhatsApp number should start with '+' (e.g., +14155238886)")
    
    if issues:
        print("\n⚠️  Issues found:")
        for issue in issues:
            print(f"   - {issue}")
        print("\nPlease double-check your credentials.")
        return
    
    print("✅ Credentials look valid!\n")
    
    # Show what will be added
    print("These lines will be added to your .env file:")
    print("-" * 50)
    print(f"TWILIO_ACCOUNT_SID={account_sid}")
    print(f"TWILIO_AUTH_TOKEN={auth_token}")
    print(f"TWILIO_WHATSAPP_NUMBER={whatsapp_number}")
    print("-" * 50)
    
    # Ask for confirmation
    confirm = input("\nUpdate .env file? (y/n): ").lower()
    
    if confirm == 'y':
        # Read existing .env
        env_path = project_root / ".env"
        
        if env_path.exists():
            with open(env_path, 'r') as f:
                lines = f.readlines()
            
            # Update or add Twilio credentials
            updated_lines = []
            twilio_keys = {'TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN', 'TWILIO_WHATSAPP_NUMBER'}
            found_keys = set()
            
            for line in lines:
                if '=' in line:
                    key = line.split('=')[0].strip()
                    if key in twilio_keys:
                        found_keys.add(key)
                        if key == 'TWILIO_ACCOUNT_SID':
                            updated_lines.append(f"TWILIO_ACCOUNT_SID={account_sid}\n")
                        elif key == 'TWILIO_AUTH_TOKEN':
                            updated_lines.append(f"TWILIO_AUTH_TOKEN={auth_token}\n")
                        elif key == 'TWILIO_WHATSAPP_NUMBER':
                            updated_lines.append(f"TWILIO_WHATSAPP_NUMBER={whatsapp_number}\n")
                    else:
                        updated_lines.append(line)
                else:
                    updated_lines.append(line)
            
            # Add missing keys
            for key in twilio_keys - found_keys:
                if key == 'TWILIO_ACCOUNT_SID':
                    updated_lines.append(f"\nTWILIO_ACCOUNT_SID={account_sid}\n")
                elif key == 'TWILIO_AUTH_TOKEN':
                    updated_lines.append(f"TWILIO_AUTH_TOKEN={auth_token}\n")
                elif key == 'TWILIO_WHATSAPP_NUMBER':
                    updated_lines.append(f"TWILIO_WHATSAPP_NUMBER={whatsapp_number}\n")
            
            # Write back
            with open(env_path, 'w') as f:
                f.writelines(updated_lines)
            
            print("\n✅ .env file updated successfully!")
        else:
            print("\n❌ .env file not found. Please create it first.")
            return
        
        print("\n📝 Next steps:")
        print("1. Restart your webhook server")
        print("2. Test sending a message")
        print("\nRun: python test_twilio_direct.py")
    else:
        print("\n❌ Cancelled. No changes made.")

if __name__ == "__main__":
    fix_env_file()