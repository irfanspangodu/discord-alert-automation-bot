"""
Test script for Discord Alert Automation Bot
"""
import os
import sys
import logging
from config import Config
from google_sheets_client import GoogleSheetsClient
from web_scraper import WebScraper
from discord_notifier import DiscordNotifier
from monitor import monitor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_configuration():
    """Test configuration validation"""
    print("🔧 Testing configuration...")
    try:
        Config.validate()
        print("✅ Configuration is valid")
        return True
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

def test_google_sheets():
    """Test Google Sheets connection"""
    print("📊 Testing Google Sheets connection...")
    try:
        client = GoogleSheetsClient()
        if client.test_connection():
            offers = client.get_offers_data()
            print(f"✅ Google Sheets connected successfully - {len(offers)} offers found")
            return True
        else:
            print("❌ Google Sheets connection failed")
            return False
    except Exception as e:
        print(f"❌ Google Sheets error: {e}")
        return False

def test_discord_webhook():
    """Test Discord webhook"""
    print("💬 Testing Discord webhook...")
    try:
        notifier = DiscordNotifier()
        if notifier.test_webhook():
            print("✅ Discord webhook working")
            return True
        else:
            print("❌ Discord webhook failed")
            return False
    except Exception as e:
        print(f"❌ Discord webhook error: {e}")
        return False

def test_web_scraper():
    """Test web scraper"""
    print("🌐 Testing web scraper...")
    try:
        scraper = WebScraper()
        
        # Test with a simple URL
        test_url = "https://httpbin.org/get"
        status, error, screenshot = scraper.check_offer_status(test_url)
        
        if status:
            print(f"✅ Web scraper working - Status: {status}")
            scraper.cleanup()
            return True
        else:
            print(f"❌ Web scraper failed - Error: {error}")
            scraper.cleanup()
            return False
    except Exception as e:
        print(f"❌ Web scraper error: {e}")
        return False

def test_reference_images():
    """Test reference images setup"""
    print("🖼️  Testing reference images...")
    try:
        ref_dir = Config.REFERENCE_IMAGES_DIR
        os.makedirs(ref_dir, exist_ok=True)
        
        active_img = os.path.join(ref_dir, 'active.png')
        sold_img = os.path.join(ref_dir, 'sold.png')
        
        if os.path.exists(active_img) and os.path.exists(sold_img):
            print("✅ Reference images found")
            return True
        else:
            print("⚠️  Reference images not found - using content analysis only")
            print(f"   Place your reference images in: {ref_dir}")
            print(f"   - active.png (for active offers)")
            print(f"   - sold.png (for sold offers)")
            return True  # Not a critical error
    except Exception as e:
        print(f"❌ Reference images error: {e}")
        return False

def test_full_workflow():
    """Test the complete workflow"""
    print("🔄 Testing complete workflow...")
    try:
        # Initialize components
        sheets_client = GoogleSheetsClient()
        web_scraper = WebScraper()
        discord_notifier = DiscordNotifier()
        
        # Get offers
        offers = sheets_client.get_offers_data()
        if not offers:
            print("⚠️  No offers found in Google Sheet")
            return True
        
        # Test with first offer
        test_offer = offers[0]
        print(f"   Testing with offer: {test_offer['link']}")
        
        # Check offer status
        status, error, screenshot = web_scraper.check_offer_status(test_offer['link'])
        print(f"   Status: {status}")
        
        if error:
            print(f"   Error: {error}")
        
        # Test notification (only if status changed)
        if status != test_offer['status']:
            print("   Sending test notification...")
            success = discord_notifier.send_offer_status_change(
                test_offer, test_offer['status'], status
            )
            if success:
                print("   ✅ Test notification sent")
            else:
                print("   ❌ Test notification failed")
        
        # Cleanup
        web_scraper.cleanup()
        
        print("✅ Complete workflow test successful")
        return True
        
    except Exception as e:
        print(f"❌ Workflow test error: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Discord Alert Bot - Test Suite")
    print("=" * 50)
    
    tests = [
        ("Configuration", test_configuration),
        ("Google Sheets", test_google_sheets),
        ("Discord Webhook", test_discord_webhook),
        ("Web Scraper", test_web_scraper),
        ("Reference Images", test_reference_images),
        ("Complete Workflow", test_full_workflow)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:20} {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Bot is ready to run.")
        return 0
    else:
        print("⚠️  Some tests failed. Please fix the issues before running the bot.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
