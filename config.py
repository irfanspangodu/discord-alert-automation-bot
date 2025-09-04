"""
Configuration management for Discord Alert Automation Bot
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for the Discord Alert Bot"""
    
    # Google Sheets Configuration
    GOOGLE_SHEETS_CREDENTIALS_FILE = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credentials.json')
    GOOGLE_SHEET_ID = os.getenv('GOOGLE_SHEET_ID', '')
    GOOGLE_SHEET_RANGE = os.getenv('GOOGLE_SHEET_RANGE', 'Sheet1!A:C')
    
    # Discord Configuration
    DISCORD_WEBHOOK_URL = os.getenv('DISCORD_WEBHOOK_URL', '')
    
    # Bot Configuration
    CHECK_INTERVAL_MINUTES = int(os.getenv('CHECK_INTERVAL_MINUTES', '5'))
    REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', '30'))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    
    # Selenium Configuration
    SELENIUM_HEADLESS = os.getenv('SELENIUM_HEADLESS', 'True').lower() == 'true'
    SELENIUM_WINDOW_SIZE = os.getenv('SELENIUM_WINDOW_SIZE', '1920,1080')
    USER_AGENT = os.getenv('USER_AGENT', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    # Image Comparison Configuration
    IMAGE_SIMILARITY_THRESHOLD = float(os.getenv('IMAGE_SIMILARITY_THRESHOLD', '0.8'))
    SCREENSHOT_DIR = os.getenv('SCREENSHOT_DIR', 'screenshots')
    REFERENCE_IMAGES_DIR = os.getenv('REFERENCE_IMAGES_DIR', 'reference_images')
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'discord_bot.log')
    
    # Status Values
    STATUS_ACTIVE = 'Active'
    STATUS_SOLD = 'Sold'
    STATUS_ERROR = 'Error'
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        required_vars = [
            'GOOGLE_SHEET_ID',
            'DISCORD_WEBHOOK_URL'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not getattr(cls, var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
        
        return True
