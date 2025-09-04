"""
Main Discord Alert Automation Bot
"""
import logging
import time
import signal
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import schedule
import threading
from config import Config
from google_sheets_client import GoogleSheetsClient
from web_scraper import WebScraper
from discord_notifier import DiscordNotifier

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class DiscordAlertBot:
    """Main Discord Alert Automation Bot class"""
    
    def __init__(self):
        """Initialize the bot"""
        self.running = False
        self.scheduler_thread = None
        self.stats = {
            'total_checks': 0,
            'status_changes': 0,
            'errors': 0,
            'last_check': None,
            'start_time': None
        }
        
        # Initialize components
        self.sheets_client = None
        self.web_scraper = None
        self.discord_notifier = None
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        logger.info("Discord Alert Bot initialized")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.stop()
        sys.exit(0)
    
    def initialize_components(self) -> bool:
        """
        Initialize all bot components
        
        Returns:
            True if all components initialized successfully, False otherwise
        """
        try:
            # Validate configuration
            Config.validate()
            
            # Initialize Google Sheets client
            logger.info("Initializing Google Sheets client...")
            self.sheets_client = GoogleSheetsClient()
            if not self.sheets_client.test_connection():
                logger.error("Failed to connect to Google Sheets")
                return False
            
            # Initialize web scraper
            logger.info("Initializing web scraper...")
            self.web_scraper = WebScraper()
            
            # Initialize Discord notifier
            logger.info("Initializing Discord notifier...")
            self.discord_notifier = DiscordNotifier()
            if not self.discord_notifier.test_webhook():
                logger.error("Failed to test Discord webhook")
                return False
            
            logger.info("All components initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            return False
    
    def start(self):
        """Start the bot"""
        try:
            if self.running:
                logger.warning("Bot is already running")
                return
            
            logger.info("Starting Discord Alert Bot...")
            
            # Initialize components
            if not self.initialize_components():
                logger.error("Failed to initialize components, cannot start bot")
                return
            
            # Set running flag
            self.running = True
            self.stats['start_time'] = datetime.now()
            
            # Send startup notification
            self.discord_notifier.send_bot_status_notification(
                'started',
                'Discord Alert Bot has started successfully',
                {
                    'Check Interval': f"{Config.CHECK_INTERVAL_MINUTES} minutes",
                    'Total Offers': len(self.sheets_client.get_offers_data())
                }
            )
            
            # Schedule the main check function
            schedule.every(Config.CHECK_INTERVAL_MINUTES).minutes.do(self._check_all_offers)
            
            # Start scheduler in separate thread
            self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
            self.scheduler_thread.start()
            
            logger.info("Discord Alert Bot started successfully")
            
            # Run initial check
            self._check_all_offers()
            
            # Keep main thread alive
            while self.running:
                time.sleep(1)
                
        except Exception as e:
            logger.error(f"Error starting bot: {e}")
            self.discord_notifier.send_bot_status_notification(
                'error',
                f'Failed to start bot: {str(e)}'
            )
            raise
    
    def stop(self):
        """Stop the bot"""
        try:
            if not self.running:
                logger.warning("Bot is not running")
                return
            
            logger.info("Stopping Discord Alert Bot...")
            self.running = False
            
            # Send shutdown notification
            if self.discord_notifier:
                self.discord_notifier.send_bot_status_notification(
                    'stopped',
                    'Discord Alert Bot has been stopped',
                    {
                        'Uptime': str(datetime.now() - self.stats['start_time']) if self.stats['start_time'] else 'Unknown',
                        'Total Checks': self.stats['total_checks'],
                        'Status Changes': self.stats['status_changes'],
                        'Errors': self.stats['errors']
                    }
                )
            
            # Cleanup components
            if self.web_scraper:
                self.web_scraper.cleanup()
            
            logger.info("Discord Alert Bot stopped")
            
        except Exception as e:
            logger.error(f"Error stopping bot: {e}")
    
    def _run_scheduler(self):
        """Run the scheduler in a separate thread"""
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(1)
            except Exception as e:
                logger.error(f"Error in scheduler: {e}")
                time.sleep(5)
    
    def _check_all_offers(self):
        """Check all offers and update their status"""
        try:
            logger.info("Starting offer check cycle...")
            self.stats['total_checks'] += 1
            self.stats['last_check'] = datetime.now()
            
            # Get all offers from Google Sheet
            offers = self.sheets_client.get_offers_data()
            if not offers:
                logger.warning("No offers found in Google Sheet")
                return
            
            logger.info(f"Checking {len(offers)} offers...")
            
            # Prepare batch updates
            updates = []
            notifications = []
            
            # Load reference images if available
            reference_images = self._load_reference_images()
            
            for offer in offers:
                try:
                    # Check current status
                    new_status, error_msg, screenshot_path = self.web_scraper.check_offer_status(
                        offer['link'], 
                        reference_images
                    )
                    
                    old_status = offer['status']
                    
                    # Update status if changed
                    if new_status != old_status:
                        logger.info(f"Status changed for {offer['link']}: {old_status} → {new_status}")
                        
                        # Add to updates
                        updates.append({
                            'row_number': offer['row_number'],
                            'status': new_status,
                            'last_checked': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
                        
                        # Add to notifications
                        notifications.append({
                            'offer_data': offer,
                            'old_status': old_status,
                            'new_status': new_status
                        })
                        
                        self.stats['status_changes'] += 1
                    else:
                        # Just update timestamp for unchanged status
                        updates.append({
                            'row_number': offer['row_number'],
                            'status': new_status,
                            'last_checked': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
                    
                    # Add delay between requests to be respectful
                    time.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Error checking offer {offer['link']}: {e}")
                    self.stats['errors'] += 1
                    
                    # Mark as error in sheet
                    updates.append({
                        'row_number': offer['row_number'],
                        'status': Config.STATUS_ERROR,
                        'last_checked': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })
            
            # Batch update Google Sheet
            if updates:
                if self.sheets_client.batch_update_offers(updates):
                    logger.info(f"Successfully updated {len(updates)} offers in Google Sheet")
                else:
                    logger.error("Failed to update some offers in Google Sheet")
            
            # Send notifications
            if notifications:
                if self.discord_notifier.send_batch_notifications(notifications):
                    logger.info(f"Successfully sent {len(notifications)} Discord notifications")
                else:
                    logger.error("Failed to send some Discord notifications")
            
            logger.info(f"Offer check cycle completed. Checked: {len(offers)}, Changes: {len(notifications)}, Errors: {self.stats['errors']}")
            
        except Exception as e:
            logger.error(f"Error in offer check cycle: {e}")
            self.stats['errors'] += 1
            
            # Send error notification
            if self.discord_notifier:
                self.discord_notifier.send_bot_status_notification(
                    'error',
                    f'Error in offer check cycle: {str(e)}'
                )
    
    def _load_reference_images(self) -> Dict[str, str]:
        """
        Load reference images for comparison
        
        Returns:
            Dictionary with reference image paths
        """
        reference_images = {}
        
        try:
            ref_dir = Config.REFERENCE_IMAGES_DIR
            
            # Look for reference images
            active_img = os.path.join(ref_dir, 'active.png')
            sold_img = os.path.join(ref_dir, 'sold.png')
            
            if os.path.exists(active_img):
                reference_images['active'] = active_img
                logger.debug("Loaded active reference image")
            
            if os.path.exists(sold_img):
                reference_images['sold'] = sold_img
                logger.debug("Loaded sold reference image")
            
            if reference_images:
                logger.info(f"Loaded {len(reference_images)} reference images")
            else:
                logger.info("No reference images found, using content analysis only")
                
        except Exception as e:
            logger.error(f"Error loading reference images: {e}")
        
        return reference_images
    
    def get_stats(self) -> Dict:
        """Get bot statistics"""
        return {
            **self.stats,
            'running': self.running,
            'uptime': str(datetime.now() - self.stats['start_time']) if self.stats['start_time'] else None
        }
    
    def force_check(self):
        """Force an immediate check of all offers"""
        logger.info("Forcing immediate offer check...")
        self._check_all_offers()

def main():
    """Main function"""
    bot = None
    try:
        # Create and start bot
        bot = DiscordAlertBot()
        bot.start()
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
        if bot:
            bot.stop()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        if bot:
            bot.stop()
        sys.exit(1)

if __name__ == "__main__":
    main()
