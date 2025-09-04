#!/usr/bin/env python3
"""
Start script for Discord Alert Automation Bot
"""
import sys
import os
import logging
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from discord_bot import DiscordAlertBot
from logger_config import bot_logger

def main():
    """Main entry point"""
    try:
        # Setup logging
        logger = bot_logger.get_logger()
        
        # Create and start bot
        bot = DiscordAlertBot()
        
        # Log startup information
        config_info = {
            'check_interval': os.getenv('CHECK_INTERVAL_MINUTES', '5'),
            'log_level': os.getenv('LOG_LEVEL', 'INFO'),
            'headless_mode': os.getenv('SELENIUM_HEADLESS', 'True')
        }
        bot_logger.log_bot_start(config_info)
        
        # Start the bot
        bot.start()
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
        if 'bot' in locals():
            bot.stop()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
