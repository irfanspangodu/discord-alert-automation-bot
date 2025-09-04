#!/usr/bin/env python3
"""
Setup script for Google Sheets credentials
"""
import os
import json
import sys
from pathlib import Path

def create_credentials_template():
    """Create a template credentials file"""
    template = {
        "type": "service_account",
        "project_id": "your-project-id",
        "private_key_id": "your-private-key-id",
        "private_key": "-----BEGIN PRIVATE KEY-----\nYOUR_PRIVATE_KEY_HERE\n-----END PRIVATE KEY-----\n",
        "client_email": "your-service-account@your-project.iam.gserviceaccount.com",
        "client_id": "your-client-id",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/your-service-account%40your-project.iam.gserviceaccount.com"
    }
    
    with open('credentials_template.json', 'w') as f:
        json.dump(template, f, indent=2)
    
    print("✅ Created credentials_template.json")
    print("📝 Please replace the placeholder values with your actual service account credentials")

def validate_credentials():
    """Validate existing credentials file"""
    if not os.path.exists('credentials.json'):
        print("❌ credentials.json not found")
        return False
    
    try:
        with open('credentials.json', 'r') as f:
            creds = json.load(f)
        
        required_fields = [
            'type', 'project_id', 'private_key', 'client_email',
            'auth_uri', 'token_uri'
        ]
        
        missing_fields = [field for field in required_fields if field not in creds]
        
        if missing_fields:
            print(f"❌ Missing required fields: {', '.join(missing_fields)}")
            return False
        
        if creds.get('private_key', '').startswith('-----BEGIN PRIVATE KEY-----'):
            print("✅ credentials.json appears to be valid")
            return True
        else:
            print("❌ Private key format appears to be invalid")
            return False
            
    except json.JSONDecodeError:
        print("❌ credentials.json is not valid JSON")
        return False
    except Exception as e:
        print(f"❌ Error validating credentials: {e}")
        return False

def test_google_sheets_connection():
    """Test Google Sheets API connection"""
    try:
        from google_sheets_client import GoogleSheetsClient
        
        print("🔗 Testing Google Sheets connection...")
        client = GoogleSheetsClient()
        
        if client.test_connection():
            offers = client.get_offers_data()
            print(f"✅ Google Sheets connected successfully - {len(offers)} offers found")
            return True
        else:
            print("❌ Google Sheets connection failed")
            return False
            
    except ImportError:
        print("❌ Required modules not installed. Run: pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"❌ Google Sheets connection error: {e}")
        return False

def main():
    """Main function"""
    print("🔧 Discord Alert Bot - Credentials Setup")
    print("=" * 50)
    
    if len(sys.argv) > 1 and sys.argv[1] == '--create-template':
        create_credentials_template()
        return
    
    # Check if credentials exist
    if not os.path.exists('credentials.json'):
        print("📋 No credentials.json found")
        print("\nTo get your Google Sheets credentials:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create a new project or select existing one")
        print("3. Enable the Google Sheets API")
        print("4. Go to IAM & Admin → Service Accounts")
        print("5. Create a new service account")
        print("6. Download the JSON key file")
        print("7. Rename it to 'credentials.json' and place it in this directory")
        print("\nOr run: python setup_credentials.py --create-template")
        return
    
    # Validate credentials
    if not validate_credentials():
        print("\nPlease fix the credentials.json file and try again")
        return
    
    # Test connection
    if test_google_sheets_connection():
        print("\n🎉 Setup complete! Your credentials are working correctly.")
        print("You can now run the bot with: python start_bot.py")
    else:
        print("\n❌ Setup incomplete. Please check your credentials and try again.")

if __name__ == "__main__":
    main()
